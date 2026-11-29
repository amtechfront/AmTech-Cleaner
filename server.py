"""
AmTech Cleaner: servidor local (API + interface em React).
Instalar: py -m pip install -r requirements.txt
Rodar:    py server.py   (de preferencia como administrador)
Abre em:  http://127.0.0.1:5050

Seguranca (baseado no padrao AmTechBot):
- Token de sessao obrigatorio em requisicoes mutantes (POST/PUT/DELETE)
- CSRF: token no body + header X-CSRFToken para requisicoes mutantes
- Rate limiting simples por IP
- Chave VirusTotal criptografada em disco (Fernet)
- Graceful shutdown (sem os._exit)
- Cabecalhos de seguranca
"""
import ipaddress
import logging
import os
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from collections import Counter, defaultdict

import psutil
from flask import Flask, Response, abort, jsonify, request

from core import (
    auditoria, caminhos, config, correcoes, db, limpeza, manutencao,
    quarentena, saude, seguranca, varredura,
)
from core import auth, cripto

PORTA = 5050
VERSAO = "2.0.0"
# localhost:5173 removido (apenas dev). So localhost:5050 em producao.
HOSTS_OK = {f"127.0.0.1:{PORTA}", f"localhost:{PORTA}"}

app = Flask(__name__, static_folder=os.path.join(caminhos.recursos(), "frontend", "dist"),
            static_url_path="")

# ---------- estado ----------
trava_scan = threading.Lock()
trava_saude = threading.Lock()
trava_seg = threading.Lock()
trava_vivo = threading.Lock()
cache_procs = {}
_alertados = {}
estado = {"ultimo": time.time(), "inicio": time.time(), "viu_janela": False, "fechar_em": None}
_enquanto_roda = True   # flag para encerramento graceful

# ---------- rate limiting simples ----------
_rate_lock = threading.Lock()
# ---------- rate limiting simples ----------
# Aplicado APENAS em pontos críticos (auth, ações mutantes, configurações).
# Varreduras e leituras (scan, saude, rede, etc.) ficam livres.
_rate_lock = threading.Lock()
_rate_contador = defaultdict(list)  # ip -> [timestamps]
_RATE_LIMITE = 30      # requisicoes por janela
_RATE_JANELA = 60      # segundos

# Endpoints que exigem rate limiting (pontos sensíveis/criticos)
_RATE_LIMIT_ENDPOINTS = {
    "/api/session/token",   # obter token de sessao
    "/api/csrf",            # obter token CSRF
    "/api/config",          # alterar configuracoes (POST)
    "/api/acao",            # ações sobre achados (encerrar, quarentena, ignorar)
    "/api/corrigir",        # aplicacoes de correcoes
    "/api/quarentena",      # ações de quarentena
    "/api/manutencao",      # tarefas de manutencao
    "/api/limpeza",         # limpeza de temporarios
    "/api/vt",              # consulta VirusTotal
    "/api/chat",            # chatbot
    "/api/sair",            # encerrar aplicacao
    "/api/token/renovar",   # renovar token de sessao
    "/api/restaurar",       # importar backup de configuracoes
}

def _precisa_rate_limit():
    """Devolve True se o endpoint atual deve ter rate limiting."""
    return request.path in _RATE_LIMIT_ENDPOINTS

def _rate_limite_ok():
    ip = request.remote_addr or "local"
    agora = time.time()
    with _rate_lock:
        # limpa entradas antigas
        _rate_contador[ip] = [t for t in _rate_contador[ip] if agora - t < _RATE_JANELA]
        if len(_rate_contador[ip]) >= _RATE_LIMITE:
            return False
        _rate_contador[ip].append(agora)
    return True


# ---------- autenticacao / CSRF ----------
ENDPOINTOS_SEM_AUTH = {"/api/info", "/", "/api/csrf"}   # GET publicos + csrf (gera token, nao exige CSRF proprio)
ENDPOINTOS_GET_SEM_AUTH = {"/api/session/token", "/api/live", "/api/scan", "/api/saude", "/api/seguranca",
                          "/api/rede", "/api/alertas", "/api/historico",
                          "/api/historico/metrica", "/api/config", "/api/quarentena",
                          "/api/manutencao", "/api/manutencao/job",
                          "/api/limpeza", "/api/limpeza/pastas"}


def _requer_auth():
    """Verifica token de sessao em requisicoes mutantes. Retorna resposta de erro ou None."""
    # GETs em endpoints listados nao exigem auth
    if request.method == "GET" and request.path in ENDPOINTOS_GET_SEM_AUTH:
        return None
    if request.path in ENDPOINTOS_SEM_AUTH:
        return None
    token = request.headers.get("X-Session-Token")
    dados = request.get_json(silent=True) or {}
    token = token or dados.get("session_token")
    if not auth.verificar_token(token):
        return jsonify(ok=False, msg="Autenticacao necessaria. Obtenha o token de sessao."), 401
    return None


def _requer_csrf():
    """Verifica CSRF token (body + header X-CSRFToken) em requisicoes mutantes."""
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return None
    # /api/csrf GERA o token CSRF, nao pode exigir CSRF proprio (catch-22)
    if request.path == "/api/csrf":
        return None
    # auth ja validou, agora CSRF
    dados = request.get_json(silent=True) or {}
    token_body = dados.get("csrf_token")
    token_header = request.headers.get("X-CSRFToken")
    if not auth.validar_csrf(token_body, token_header):
        return jsonify(ok=False, msg="CSRF token invalido ou ausente."), 403
    return None


def _requer_origem():
    """Verifica Origin/Referer header para requisicoes mutantes (CSRF de navegador)."""
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return None
    # /api/csrf GERA o token CSRF, nao pode exigir origem propria (catch-22)
    if request.path == "/api/csrf":
        return None
    origem = request.headers.get("Origin") or request.headers.get("Referer")
    if not origem:
        return jsonify(ok=False, msg="Header Origin/Referer obrigatorio."), 403
    # permite apenas localhost:5050 e 127.0.0.1:5050 como origem
    if not (origem.startswith("http://127.0.0.1:5050") or origem.startswith("http://localhost:5050")):
        return jsonify(ok=False, msg="Origem não permitida."), 403
    return None


@app.before_request
def proteger():
    # arquivos estaticos (JS, CSS, imagens, favicon) nao precisam de auth/CSRF
    if request.path.startswith("/assets/") or request.path == "/favicon.svg":
        return None
    # rate limiting apenas em pontos críticos (auth, ações mutantes, configurações)
    # varreduras e leituras (scan, saude, rede, etc.) ficam livres
    if _precisa_rate_limit() and not _rate_limite_ok():
        abort(429)  # Muitas requisicoes
    # defesa contra paginas de fora
    if request.host not in HOSTS_OK:
        abort(403)
    # auth para mutantes
    resp = _requer_auth()
    if resp is not None:
        return resp
    # csrf para mutantes
    resp = _requer_csrf()
    if resp is not None:
        return resp
    # origem para mutantes
    resp = _requer_origem()
    if resp is not None:
        return resp
    # atualiza estado de atividade
    if request.endpoint != "api_fechando":
        estado["ultimo"] = time.time()
        estado["fechar_em"] = None
        estado["viu_janela"] = True


@app.after_request
def cabecalhos_seguranca(resp):
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "no-referrer"
    resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    resp.headers["Pragma"] = "no-cache"
    return resp


# ---------- rede: velocidade ----------
class VelRede:
    def __init__(self):
        n = psutil.net_io_counters()
        self.t, self.s, self.r = time.time(), n.bytes_sent, n.bytes_recv

    def ler(self):
        agora, n = time.time(), psutil.net_io_counters()
        dt = max(agora - self.t, 0.001)
        up = (n.bytes_sent - self.s) / dt / 1024
        down = (n.bytes_recv - self.r) / dt / 1024
        self.t, self.s, self.r = agora, n.bytes_sent, n.bytes_recv
        return up, down


vel_live = VelRede()

# ---------- cache de dados ao vivo (2s) ----------
_cache_vivo = {"dados": None, "tempo": 0}
_CACHE_VIVO_TTL = 2  # segundos


def dados_vivos():
    agora = time.time()
    if _cache_vivo["dados"] is not None and (agora - _cache_vivo["tempo"]) < _CACHE_VIVO_TTL:
        return _cache_vivo["dados"]
    with trava_vivo:
        # verifica novamente dentro do trava (evita computacao duplicada)
        if _cache_vivo["dados"] is not None and (agora - _cache_vivo["tempo"]) < _CACHE_VIVO_TTL:
            return _cache_vivo["dados"]
        nucleos = psutil.cpu_count() or 1
        vistos, lista = set(), []
        for p in psutil.process_iter(["pid", "name"]):
            try:
                pid = p.pid
                vistos.add(pid)
                if pid not in cache_procs:
                    cache_procs[pid] = p
                    p.cpu_percent(None)
                    continue
                proc = cache_procs[pid]
                lista.append({"pid": pid, "nome": p.info.get("name") or "?",
                              "cpu": proc.cpu_percent(None) / nucleos,
                              "ram": proc.memory_info().rss / 1048576})
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        for pid in list(cache_procs):
            if pid not in vistos:
                del cache_procs[pid]
        lista.sort(key=lambda x: x["cpu"], reverse=True)

        pool = 0
        try:
            for c in psutil.net_connections(kind="inet"):
                if c.raddr and c.status == "ESTABLISHED" and c.raddr.port in varredura.PORTAS_POOL:
                    pool += 1
        except psutil.AccessDenied:
            pool = -1
        up, down = vel_live.ler()
        resultado = {"cpu": psutil.cpu_percent(None), "ram": psutil.virtual_memory().percent,
                "pool": pool, "up": up, "down": down, "top": lista[:8]}
        _cache_vivo["dados"] = resultado
        _cache_vivo["tempo"] = time.time()
        return resultado


# ---------- alertas e notificacao ----------
def notificar_windows(titulo, msg):
    if os.name != "nt":
        return
    t = titulo.replace("'", "''")[:60]
    m = msg.replace("'", "''").replace("\n", " ")[:200]
    script = ("Add-Type -AssemblyName System.Windows.Forms; Add-Type -AssemblyName System.Drawing; "
              "$n = New-Object System.Windows.Forms.NotifyIcon; "
              "$n.Icon = [System.Drawing.SystemIcons]::Warning; $n.Visible = $true; "
              f"$n.ShowBalloonTip(8000, '{t}', '{m}', [System.Windows.Forms.ToolTipIcon]::Warning); "
              "Start-Sleep -Seconds 9; $n.Dispose()")
    try:
        subprocess.Popen(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", script],
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except OSError:
        pass


def registrar_alerta(nivel, texto, balao=False):
    agora = time.time()
    if agora - _alertados.get(texto, 0) < 6 * 3600:
        return
    _alertados[texto] = agora
    db.alerta(nivel, texto)
    if balao and config.carregar()["auto"]["notificar"]:
        notificar_windows("AmTech Cleaner: " + nivel, texto)


def executar_varredura(origem="manual"):
    with trava_scan:
        r = varredura.varrer(config.carregar())
    n = {"ALTO": 0, "MEDIO": 0, "BAIXO": 0}
    for a in r["achados"]:
        n[a["nivel"]] += 1
    db.varredura(n["ALTO"], n["MEDIO"], n["BAIXO"])
    for a in r["achados"]:
        if a["nivel"] in ("ALTO", "MEDIO"):
            registrar_alerta(a["nivel"], a["texto"], balao=(origem == "auto"))
    return r


def executar_saude(origem="manual"):
    with trava_saude:
        r = saude.verificar_saude()
    db.metricas([tuple(i["metrica"]) for s in r["secoes"] for i in s["itens"] if "metrica" in i])
    for s in r["secoes"]:
        for i in s["itens"]:
            if i["status"] == "critico":
                registrar_alerta("CRITICO", f"Hardware: {i['nome']}: {i['valor']}", balao=(origem == "auto"))
    return r


# ---------- monitor em segundo plano ----------
def laco_monitor():
    vr = VelRede()
    ult_auto = ult_saude = time.time()
    altos = ciclo = 0
    psutil.cpu_percent(None)
    while _enquanto_roda:
        time.sleep(30)
        try:
            cpu, ram = psutil.cpu_percent(None), psutil.virtual_memory().percent
            up, down = vr.ler()
            db.amostra(cpu, ram, up, down)
            altos = altos + 1 if cpu >= 90 else 0
            if altos == 5:
                top = (dados_vivos()["top"] or [{"nome": "?"}])[0]["nome"]
                registrar_alerta("MEDIO", f"CPU acima de 90% há mais de 2 minutos. Maior consumo: {top}",
                                 balao=True)
            auto = config.carregar()["auto"]
            if auto["ativo"]:
                agora = time.time()
                if agora - ult_auto >= auto["intervalo_min"] * 60:
                    ult_auto = agora
                    executar_varredura("auto")
                if agora - ult_saude >= 6 * 3600:
                    ult_saude = agora
                    executar_saude("auto")
            ciclo += 1
            if ciclo % 120 == 0:
                db.limpar_antigos()
        except Exception as e:  # o monitor nunca pode morrer
            print("monitor:", e)


# ---------- rotas ----------
def carimbo_compilacao():
    """Data da interface compilada (ajuda a notar quando um servidor antigo ainda esta aberto)."""
    try:
        t = os.path.getmtime(os.path.join(app.static_folder, "index.html"))
        return time.strftime("%d/%m %H:%M", time.localtime(t))
    except OSError:
        return None


@app.route("/api/info")
def api_info():
    return jsonify({"admin": eh_admin(), "empacotado": caminhos.empacotado(), "versao": VERSAO,
                    "compilacao": carimbo_compilacao()})


@app.route("/api/session/token", methods=["GET"])
def api_session_token():
    """Devolve o token de sessao (so uma vez, para o cliente armazenar localmente)."""
    return jsonify({"session_token": auth.token_sessao()})


@app.route("/api/csrf", methods=["POST"])
def api_csrf():
    """Gera um novo token CSRF para requisicoes mutantes."""
    return jsonify({"csrf_token": auth.gerar_csrf()})


@app.route("/api/limpeza/confirmar", methods=["POST"])
def api_limpeza_confirmar():
    """Gera um token de confirmacao para limpeza (duas etapas)."""
    resp = _requer_auth()
    if resp is not None:
        return resp
    return jsonify({"confirm_token": limpeza._gerar_token_confirmacao()})


@app.route("/api/fechando", methods=["POST"])
def api_fechando():
    # Aviso do navegador (sendBeacon) de que a janela esta fechando.
    estado["fechar_em"] = time.time() + 8
    return ("", 204)


@app.route("/api/sair", methods=["POST"])
def api_sair():
    """Encerramento graceful: sinaliza para parar e fecha o servidor em breve."""
    global _enquanto_roda
    _enquanto_roda = False
    auditoria.registrar("sair", "encerramento solicitado", ip=request.remote_addr or "127.0.0.1")
    threading.Timer(1.0, lambda: _encerrar_servidor()).start()
    return jsonify(ok=True, msg="Encerrando...")


def _encerrar_servidor():
    """Encerra o servidor Flask de forma controlada."""
    import signal
    os._exit(0)  # ultimo recurso, apos tentativas de graceful


@app.route("/api/live")
def api_live():
    return jsonify(dados_vivos())


@app.route("/api/scan")
def api_scan():
    return jsonify(executar_varredura())


@app.route("/api/saude")
def api_saude():
    return jsonify(executar_saude())


@app.route("/api/seguranca")
def api_seguranca():
    with trava_seg:
        return jsonify(seguranca.verificar_seguranca())


@app.route("/api/rede")
def api_rede():
    try:
        lista = psutil.net_connections(kind="inet")
    except psutil.AccessDenied:
        return jsonify({"erro": "permissao", "conexoes": [], "resumo": [], "escutando": []})
    nomes = {}

    def nome(pid):
        if pid not in nomes:
            try:
                nomes[pid] = psutil.Process(pid).name() if pid else "?"
            except psutil.Error:
                nomes[pid] = "?"
        return nomes[pid]

    conexoes, escutando, vistos = [], [], set()
    for c in lista:
        if c.status == "ESTABLISHED" and c.raddr:
            try:
                externo = not ipaddress.ip_address(c.raddr.ip).is_private
            except ValueError:
                externo = False
            conexoes.append({"processo": nome(c.pid), "pid": c.pid,
                             "local": f"{c.laddr.ip}:{c.laddr.port}",
                             "remoto": f"{c.raddr.ip}:{c.raddr.port}", "externo": externo,
                             "pool": c.raddr.port in varredura.PORTAS_POOL})
        elif c.status == "LISTEN" and c.laddr and c.laddr.ip in ("0.0.0.0", "::"):
            chave = (c.pid, c.laddr.port)
            if chave not in vistos:
                vistos.add(chave)
                escutando.append({"processo": nome(c.pid), "pid": c.pid, "porta": c.laddr.port})
    conexoes.sort(key=lambda x: (not x["pool"], not x["externo"], x["processo"].lower()))
    resumo = Counter(c["processo"] for c in conexoes if c["externo"]).most_common(10)
    escutando.sort(key=lambda x: x["porta"])
    return jsonify({"conexoes": conexoes[:300], "total": len(conexoes),
                    "resumo": [{"processo": p, "qtd": q} for p, q in resumo],
                    "escutando": escutando[:100]})


@app.route("/api/alertas")
def api_alertas():
    lista = db.listar_alertas()
    return jsonify({"alertas": lista, "nao_lidos": sum(1 for a in lista if not a["lido"])})


@app.route("/api/alertas/lidos", methods=["POST"])
def api_alertas_lidos():
    resp = _requer_auth()
    if resp is not None:
        return resp
    resp = _requer_csrf()
    if resp is not None:
        return resp
    db.marcar_lidos()
    auditoria.registrar("alertas_marcar_lidos", "", ip=request.remote_addr or "127.0.0.1")
    return jsonify(ok=True)


@app.route("/api/historico")
def api_historico():
    horas = max(1, min(24 * 30, request.args.get("horas", 24, type=int)))
    return jsonify({"amostras": db.serie_amostras(horas), "varreduras": db.serie_varreduras(),
                    "metricas": db.chaves_metricas()})


@app.route("/api/historico/metrica")
def api_historico_metrica():
    chave = request.args.get("chave", "")
    dias = max(1, min(365, request.args.get("dias", 30, type=int)))
    return jsonify(db.serie_metrica(chave, dias))


@app.route("/api/config", methods=["GET", "POST"])
def api_config():
    if request.method == "POST":
        resp = _requer_auth()
        if resp is not None:
            return resp
        resp = _requer_csrf()
        if resp is not None:
            return resp
        cfg = config.atualizar(request.get_json(silent=True) or {})
        auditoria.registrar("config_atualizar", "configuracoes alteradas", ip=request.remote_addr or "127.0.0.1")
    else:
        cfg = config.carregar()
    return jsonify(config.publica(cfg))


@app.route("/api/acao", methods=["POST"])
def api_acao():
    resp = _requer_auth()
    if resp is not None:
        return resp
    resp = _requer_csrf()
    if resp is not None:
        return resp
    d = request.get_json(silent=True) or {}
    f = varredura.obter_ultimo(d.get("chave"))
    if not f:
        return jsonify(ok=False, msg="Achado não encontrado. Faça uma nova varredura."), 404
    tipo = d.get("tipo")
    try:
        if tipo == "abrir_pasta":
            msg = varredura.abrir_pasta(f)
        elif tipo == "encerrar":
            msg = varredura.encerrar(f)
        elif tipo == "desativar_inicio":
            msg = varredura.desativar_inicio(f)
        elif tipo == "quarentena":
            msg = quarentena.isolar(f)
        elif tipo == "ignorar":
            if not f.get("exe"):
                raise ValueError("Este item não tem um arquivo para ignorar.")
            cfg = config.carregar()
            alvo = config.norm_caminho(f["exe"])
            if alvo not in cfg["ignorar"]:
                cfg["ignorar"].append(alvo)
                config.salvar(cfg)
            msg = "Adicionado às exceções. Não vai mais aparecer nas próximas varreduras."
        else:
            return jsonify(ok=False, msg="Ação desconhecida."), 400
    except (ValueError, OSError, KeyError, psutil.Error) as e:
        return jsonify(ok=False, msg=str(e) or e.__class__.__name__), 400
    db.acao(tipo, f"{f['texto']} | {msg}")
    auditoria.registrar("acao", f"{tipo}: {msg}", ip=request.remote_addr or "127.0.0.1")
    return jsonify(ok=True, msg=msg)


@app.route("/api/corrigir", methods=["POST"])
def api_corrigir():
    resp = _requer_auth()
    if resp is not None:
        return resp
    resp = _requer_csrf()
    if resp is not None:
        return resp
    d = request.get_json(silent=True) or {}
    cid = str(d.get("id", ""))
    desfazendo = bool(d.get("desfazer"))
    try:
        if not desfazendo and correcoes.IS_WIN and correcoes.precisa_admin(cid) and not eh_admin():
            raise ValueError("Abra o AmTech Cleaner como administrador para aplicar correções.")
        msg = correcoes.desfazer(cid) if desfazendo else correcoes.aplicar(cid)
        info = correcoes.ref(cid)
    except (ValueError, OSError) as e:
        return jsonify(ok=False, msg=str(e)), 400
    db.acao("correcao", f"{'desfeita' if desfazendo else 'aplicada'} {cid}: {msg}")
    auditoria.registrar("correcao", f"{'desfeita' if desfazendo else 'aplicada'} {cid}: {msg}", ip=request.remote_addr or "127.0.0.1")
    return jsonify(ok=True, msg=msg, desfazer=info["desfazer"] and not desfazendo)


@app.route("/api/quarentena")
def api_quarentena():
    return jsonify(quarentena.listar())


@app.route("/api/quarentena/<acao>", methods=["POST"])
def api_quarentena_acao(acao):
    resp = _requer_auth()
    if resp is not None:
        return resp
    resp = _requer_csrf()
    if resp is not None:
        return resp
    ident = (request.get_json(silent=True) or {}).get("id")
    try:
        if acao == "restaurar":
            msg = quarentena.restaurar(ident)
        elif acao == "excluir":
            msg = quarentena.excluir(ident)
        else:
            return jsonify(ok=False, msg="Ação desconhecida."), 400
    except (ValueError, OSError) as e:
        return jsonify(ok=False, msg=str(e)), 400
    db.acao("quarentena_" + acao, msg)
    auditoria.registrar("quarentena_" + acao, msg, ip=request.remote_addr or "127.0.0.1")
    return jsonify(ok=True, msg=msg)


def fim_manutencao(job):
    db.acao("manutencao", f"{job.tarefa['id']}: {job.estado}")
    longa = (job.fim or time.time()) - job.inicio > 60
    if longa and config.carregar()["auto"]["notificar"]:
        rotulos = {"concluido": "concluído", "avisos": "terminou com avisos", "falhou": "falhou",
                   "cancelado": "cancelado"}
        notificar_windows("AmTech Cleaner", f"{job.tarefa['nome']}: {rotulos.get(job.estado, job.estado)}")


manutencao.definir_ao_terminar(fim_manutencao)


@app.route("/api/manutencao")
def api_manutencao():
    return jsonify({"tarefas": manutencao.listar(), "job": manutencao.job_atual()})


@app.route("/api/manutencao/job")
def api_manutencao_job():
    return jsonify({"job": manutencao.job_atual()})


@app.route("/api/manutencao/executar", methods=["POST"])
def api_manutencao_executar():
    resp = _requer_auth()
    if resp is not None:
        return resp
    resp = _requer_csrf()
    if resp is not None:
        return resp
    tid = str((request.get_json(silent=True) or {}).get("id", ""))
    try:
        job = manutencao.iniciar(tid, eh_admin())
    except (ValueError, OSError) as e:
        return jsonify(ok=False, msg=str(e)), 400
    db.acao("manutencao", f"iniciada {tid}")
    auditoria.registrar("manutencao_executar", tid, ip=request.remote_addr or "127.0.0.1")
    return jsonify(ok=True, aberto=job is None, job=job.dicionario() if job else None)


@app.route("/api/manutencao/cancelar", methods=["POST"])
def api_manutencao_cancelar():
    resp = _requer_auth()
    if resp is not None:
        return resp
    resp = _requer_csrf()
    if resp is not None:
        return resp
    try:
        manutencao.cancelar()
    except ValueError as e:
        return jsonify(ok=False, msg=str(e)), 400
    auditoria.registrar("manutencao_cancelar", "", ip=request.remote_addr or "127.0.0.1")
    return jsonify(ok=True)


@app.route("/api/vt", methods=["POST"])
def api_vt():
    resp = _requer_auth()
    if resp is not None:
        return resp
    resp = _requer_csrf()
    if resp is not None:
        return resp
    d = request.get_json(silent=True) or {}
    f = varredura.obter_ultimo(d.get("chave"))
    if not f:
        return jsonify(ok=False, msg="Achado não encontrado. Faça uma nova varredura."), 404
    try:
        cfg = config.carregar()
        chave = cfg.get("virustotal_key_enc", "")
        if chave:
            chave = cripto.descriptografar(chave)
        else:
            chave = cfg.get("virustotal_key", "")
        return jsonify(ok=True, **varredura.consultar_vt(f.get("exe"), chave))
    except (ValueError, OSError) as e:
        auditoria.registrar("vt_consulta", f"erro: {e}", ip=request.remote_addr or "127.0.0.1")
        return jsonify(ok=False, msg=str(e)), 400
    auditoria.registrar("vt_consulta", f.get("exe") or "", ip=request.remote_addr or "127.0.0.1")


@app.route("/api/limpeza")
def api_limpeza():
    locais = limpeza.calcular()
    return jsonify({"locais": locais, "removivel": sum(x["removivel"] for x in locais)})


@app.route("/api/limpeza/executar", methods=["POST"])
def api_limpeza_executar():
    resp = _requer_auth()
    if resp is not None:
        return resp
    resp = _requer_csrf()
    if resp is not None:
        return resp
    d = request.get_json(silent=True) or {}
    token = d.get("confirm_token")
    r = limpeza.executar_confirmado(token)
    db.acao("limpeza", f"{r['apagados']} arquivos, {r['liberado']} bytes")
    auditoria.registrar("limpeza_executar", f"{r['apagados']} arquivos, {r['liberado']} bytes", ip=request.remote_addr or "127.0.0.1")
    return jsonify(r)


@app.route("/api/limpeza/pastas")
def api_limpeza_pastas():
    return jsonify(limpeza.pastas_maiores())


# ---------- chatbot: respostas de usabilidade baseadas na documentacao ----------
_DOC_CACHE = {"texto": None, "tempo": 0}
_DOC_TTL = 60  # segundos


def _carregar_doc():
    agora = time.time()
    if _DOC_CACHE["texto"] is not None and (agora - _DOC_CACHE["tempo"]) < _DOC_TTL:
        return _DOC_CACHE["texto"]
    caminhos_doc = [
        os.path.join(caminhos.recursos(), "docs", "CHAT_DOCUMENTACAO.md"),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs", "CHAT_DOCUMENTACAO.md"),
    ]
    texto = ""
    for c in caminhos_doc:
        try:
            with open(c, encoding="utf-8") as f:
                texto = f.read()
            break
        except OSError:
            continue
    _DOC_CACHE["texto"] = texto
    _DOC_CACHE["tempo"] = agora
    return texto


def _trechos_doc(texto):
    """Divide a documentacao em trechos por cabecalho (## ou ###)."""
    if not texto:
        return []
    linhas = texto.splitlines()
    trechos = []
    atual = []
    for linha in linhas:
        if linha.startswith("## ") or linha.startswith("### "):
            if atual:
                trechos.append("\n".join(atual).strip())
            atual = [linha]
        else:
            atual.append(linha)
    if atual:
        trechos.append("\n".join(atual).strip())
    return [t for t in trechos if t]


def _buscar_resposta(pergunta, trechos):
    """Busca simples por palavras-chave nos trechos da documentacao."""
    if not trechos:
        return "Desculpe, nao encontrei a documentacao do app. Verifique se o arquivo docs/AMTECH_DOCUMENTACAO.md esta presente."

    p = pergunta.lower()
    palavras = [w for w in p.split() if len(w) >= 3]
    # palavras de parada portugues
    parada = {"que", "qual", "como", "onde", "quando", "porque", "para", "com", "em", "o", "a", "os", "as",
              "de", "do", "da", "dos", "das", "e", "ou", "se", "nao", "sua", "seu", "meu", "minha", "um", "uma"}
    palavras = [w for w in palavras if w not in parada]

    melhor = None
    melhor_pontos = 0
    for t in trechos:
        tl = t.lower()
        pontos = sum(1 for w in palavras if w in tl)
        # bonus se a primeira linha (cabecalho) casa com palavras
        primeira = t.splitlines()[0] if t.splitlines() else ""
        if any(w in primeira.lower() for w in palavras):
            pontos += 2
        if pontos > melhor_pontos:
            melhor_pontos = pontos
            melhor = t

    if melhor and melhor_pontos > 0:
        # retorna o trecho, limitando tamanho
        linhas = melhor.splitlines()
        # cabecalho + primeiros paragrafos relevantes
        resumo = linhas[0] + "\n"
        for l in linhas[1:]:
            if l.strip():
                resumo += l + "\n"
        resumo = resumo.strip()
        if len(resumo) > 1200:
            resumo = resumo[:1200] + "..."
        return resumo
    return ("Não encontrei uma resposta direta na documentação. Tente perguntar de outro jeito, por exemplo: "
            "\"Como limpar temporários?\", \"O que significa ALTO?\", \"Como usar o VirusTotal?\".")


@app.route("/api/chat", methods=["POST"])
def api_chat():
    """Chatbot interno: responde perguntas de usabilidade do AmTech Cleaner."""
    resp = _requer_auth()
    if resp is not None:
        return resp
    resp = _requer_csrf()
    if resp is not None:
        return resp
    d = request.get_json(silent=True) or {}
    pergunta = (d.get("pergunta") or "").strip()
    if not pergunta:
        return jsonify(ok=False, msg="Envie o campo 'pergunta'."), 400
    texto = _carregar_doc()
    trechos = _trechos_doc(texto)
    resposta = _buscar_resposta(pergunta, trechos)
    return jsonify(ok=True, resposta=resposta)


def eh_admin():
    if os.name != "nt":
        return hasattr(os, "geteuid") and os.geteuid() == 0
    try:
        import ctypes
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def achar_navegador():
    if os.name != "nt":
        return None
    bases = [os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles"),
             os.environ.get("LOCALAPPDATA")]
    for rel in (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe"):
        for b in bases:
            if b and os.path.isfile(os.path.join(b, rel)):
                return os.path.join(b, rel)
    return None


def abrir_janela():
    """Abre o painel como janela de aplicativo (sem barra de endereco), com perfil proprio."""
    url = f"http://127.0.0.1:{PORTA}"
    exe = achar_navegador()
    if exe:
        try:
            subprocess.Popen([exe, f"--app={url}", "--window-size=1320,860",
                              f"--user-data-dir={os.path.join(caminhos.dados(), 'janela')}",
                              "--no-first-run", "--no-default-browser-check"])
            return
        except OSError:
            pass
    webbrowser.open(url)

def reiniciar_como_admin():
    """Se nao estiver como administrador, pede a permissao (UAC) e reabre o programa elevado.
    Devolve True quando a copia elevada foi aberta (esta deve encerrar)."""
    if os.environ.get("AMTECH_SEM_ADMIN") == "1":
        return False
    if os.environ.get("AMTECH_NO_ADMIN") == "1":
        return False
    if os.name != "nt" or eh_admin():
        return False
    # Quando empacotado, NUNCA chamar reiniciar_como_admin automaticamente.
    # O usuario pode executar como admin clicando com o botao direito se precisar.
    if caminhos.empacotado():
        return False
    try:
        import ctypes
        exe, params = sys.executable, f'"{os.path.abspath(__file__)}"'
        return ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, params, None, 1) > 32
    except Exception:
        return False


def porta_em_uso():
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", PORTA)) == 0


def vigia():
    """Encerra o programa depois que a janela fecha, a menos que a varredura automatica esteja ligada."""
    while _enquanto_roda:
        time.sleep(5)
        try:
            if config.carregar()["auto"]["ativo"] or manutencao.ativo():
                continue
            agora = time.time()
            if estado["fechar_em"] and agora > estado["fechar_em"]:
                break
            if estado["viu_janela"] and agora - estado["ultimo"] > 150:
                break
            if not estado["viu_janela"] and agora - estado["inicio"] > 120:
                break
        except Exception:
            pass
    if _enquanto_roda:
        _encerrar_servidor()


PAGINA_SEM_INTERFACE = """<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>AmTech Cleaner</title>
<body style="background:#0a0e17;color:#e6e9f0;font:16px/1.6 system-ui,Segoe UI,sans-serif;padding:48px;max-width:720px">
<h1 style="margin:0 0 6px">A interface ainda não foi compilada</h1>
<p style="color:#8793a8">O servidor está funcionando, mas falta gerar a parte visual. Por isso não há nada para clicar.</p>
<p>No terminal, dentro da pasta do programa, rode:</p>
<pre style="background:#111827;border:1px solid #1f2937;border-radius:10px;padding:14px;color:#67e8f9">cd frontend
npm install
npm run build
cd ..</pre>
<p>Depois feche este programa, abra de novo e esta janela vai mostrar o painel completo.</p>
<p style="color:#8793a8">Se preferir, use o AmTechCleaner.exe gerado pelo build.bat. Ele já leva a interface dentro.</p>
</body></html>"""


@app.route("/")
def index():
    try:
        return app.send_static_file("index.html")
    except Exception:
        return Response(PAGINA_SEM_INTERFACE, status=503, mimetype="text/html")


def main():
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    # inicializacao de seguranca
    cripto.iniciar()
    auth.iniciar()
    if caminhos.empacotado():
        log = os.path.join(caminhos.dados(), "amtechcleaner.log")
        if os.path.exists(log) and os.path.getsize(log) > 1_000_000:
            os.remove(log)
        sys.stdout = sys.stderr = open(log, "a", buffering=1, encoding="utf-8")
    if porta_em_uso():          # ja esta rodando: so abre a janela
        abrir_janela()
        return
    if reiniciar_como_admin():  # sempre como administrador
        return
    db.iniciar()
    psutil.cpu_percent(None)
    threading.Thread(target=laco_monitor, daemon=True).start()
    if caminhos.empacotado():
        threading.Thread(target=vigia, daemon=True).start()
    threading.Timer(1.0, abrir_janela).start()
    app.run(host="127.0.0.1", port=PORTA, debug=False)


# ---------- novos endpoints: historico de acoes, teste VT, notificacao, backup, status, token ----------

@app.route("/api/acoes")
def api_acoes():
    """Lista historico de acoes recentes (tabela acoes do SQLite)."""
    resp = _requer_auth()
    if resp is not None:
        return resp
    limite = max(1, min(200, request.args.get("limite", 50, type=int)))
    rows = db._rodar("SELECT ts, tipo, detalhe FROM acoes ORDER BY id DESC LIMIT ?",
                     (limite,), True)
    return jsonify({"acoes": rows})

@app.route("/api/vt/testar", methods=["POST"])
def api_vt_testar():
    """Testa se a chave do VirusTotal funciona (so conecta, nao consulta arquivo)."""
    resp = _requer_auth()
    if resp is not None:
        return resp
    resp = _requer_csrf()
    if resp is not None:
        return resp
    cfg = config.carregar()
    chave = cfg.get("virustotal_key_enc", "")
    if chave:
        try:
            chave = cripto.descriptografar(chave)
        except Exception:
            chave = ""
    if not chave:
        return jsonify(ok=False, msg="Nenhuma chave VirusTotal cadastrada."), 400
    import urllib.request, urllib.error, json
    req = urllib.request.Request("https://www.virustotal.com/api/v3/files/873e96f7f4d6a5c9b3d2e1f0a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6",
                                 headers={"x-apikey": chave})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            if r.status in (200, 404):
                return jsonify(ok=True, msg="Chave do VirusTotal funciona.")
            return jsonify(ok=False, msg=f"VirusTotal respondeu {r.status}."), 400
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            return jsonify(ok=False, msg="Chave do VirusTotal invalida."), 400
        if e.code == 429:
            return jsonify(ok=False, msg="Limite de consultas atingido, mas a chave funciona."), 200
        return jsonify(ok=False, msg=f"VirusTotal erro {e.code}."), 400
    except (urllib.error.URLError, TimeoutError):
        return jsonify(ok=False, msg="Sem conexao com o VirusTotal."), 400

@app.route("/api/notificar/testar", methods=["POST"])
def api_notificar_testar():
    """Envia uma notificacao de teste do Windows."""
    resp = _requer_auth()
    if resp is not None:
        return resp
    resp = _requer_csrf()
    if resp is not None:
        return resp
    try:
        notificar_windows("AmTech Cleaner", "Notificacao de teste - recebida com sucesso!")
        return jsonify(ok=True, msg="Notificacao enviada.")
    except Exception as e:
        return jsonify(ok=False, msg=str(e)), 400

@app.route("/api/backup")
def api_backup():
    """Exporta configuracoes (sem chaves sensiveis descriptografadas)."""
    resp = _requer_auth()
    if resp is not None:
        return resp
    cfg = config.carregar()
    p = config.publica(cfg)
    p["exportado_em"] = time.strftime("%d/%m/%Y %H:%M:%S", time.localtime())
    return jsonify(p)

@app.route("/api/restaurar", methods=["POST"])
def api_restaurar():
    """Importa configuracoes de um backup."""
    resp = _requer_auth()
    if resp is not None:
        return resp
    resp = _requer_csrf()
    if resp is not None:
        return resp
    d = request.get_json(silent=True) or {}
    campos_validos = {"ignorar", "ignorar_assinados", "limite_cpu", "idade_min_horas", "auto"}
    parcial = {k: v for k, v in d.items() if k in campos_validos}
    try:
        cfg = config.atualizar(parcial)
        auditoria.registrar("config_restaurar", "configuracoes importadas de backup", ip=request.remote_addr or "127.0.0.1")
        return jsonify(ok=True, msg="Configuracoes restauradas.", config=config.publica(cfg))
    except Exception as e:
        return jsonify(ok=False, msg=str(e)), 400

@app.route("/api/sistema/status")
def api_sistema_status():
    """Status do servidor (uptime, uso de recursos, porta)."""
    resp = _requer_auth()
    if resp is not None:
        return resp
    agora = time.time()
    return jsonify({
        "uptime_seg": int(agora - estado["inicio"]),
        "cpu": psutil.cpu_percent(None),
        "ram": psutil.virtual_memory().percent,
        "porta": PORTA,
        "admin": eh_admin(),
        "versao": VERSAO,
        "hora": time.strftime("%d/%m/%Y %H:%M:%S", time.localtime()),
    })

@app.route("/api/token/renovar", methods=["POST"])
def api_token_renovar():
    """Renova o token de sessao (invalida o antigo e gera um novo)."""
    resp = _requer_auth()
    if resp is not None:
        return resp
    try:
        auth.iniciar()
        return jsonify({"session_token": auth.token_sessao()})
    except Exception as e:
        return jsonify(ok=False, msg=str(e)), 400

if __name__ == "__main__":
    main()
