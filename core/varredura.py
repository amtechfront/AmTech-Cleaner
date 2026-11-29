"""Varredura de ameacas: processos, rede, inicializacao, assinatura digital,
VirusTotal e acoes sobre os achados."""
import hashlib
import json
import os
import re
import subprocess
import threading
import time
import urllib.error
import urllib.request

import psutil

try:
    import winreg
except ImportError:
    winreg = None

from core import saude

NOMES_SUSPEITOS = [
    "xmrig", "minerd", "cpuminer", "nbminer", "t-rex", "trex", "phoenixminer",
    "ethminer", "lolminer", "gminer", "nanominer", "teamredminer", "cgminer",
    "bfgminer", "claymore", "ccminer", "xmr-stak", "srbminer", "kryptex",
    "nicehash", "minergate",
]
PALAVRAS_CMD = [
    "stratum+tcp", "stratum+ssl", "stratum2", "--donate-level", "randomx",
    "cryptonight", "moneroocean", "nanopool", "2miners", "ethermine",
    "f2pool", "hashvault", "supportxmr", "-o pool",
]
PORTAS_POOL = {3333, 4444, 5555, 7777, 8888, 9999, 14433, 14444, 45560, 45700}
PASTAS_SUSPEITAS = ["\\temp\\", "\\appdata\\roaming\\", "\\programdata\\",
                    "\\users\\public\\", "\\downloads\\"]
PROTEGIDOS = {"system", "registry", "smss.exe", "csrss.exe", "wininit.exe", "winlogon.exe",
              "services.exe", "lsass.exe", "memcompression", "secure system"}
RUN = r"Software\\Microsoft\\Windows\\CurrentVersion\\Run"

ULTIMOS = {}          # chave -> achado da ultima varredura (acoes so valem para estes)
_ultimos_lock = threading.Lock()   # protege ULTIMOS entre threads
_cache_assin = {}     # (caminho, mtime) -> (status, assinante)


# ---------- assinatura digital ----------
def _cn(subject):
    m = re.search(r'CN=("[^"]+"|[^,]+)', subject or "")
    return m.group(1).strip('"') if m else ""


def exe_do_comando(cmd):
    m = re.match(r'\s*"?([^"]+?\.exe)', cmd or "", re.I)
    return os.path.expandvars(m.group(1)) if m else ""


def assinaturas(caminhos):
    """{caminho: (status, assinante)}. Uma chamada de PowerShell por lote de 30 arquivos."""
    resultado, pendentes = {}, []
    for c in dict.fromkeys(caminhos):
        try:
            chave = (c, os.path.getmtime(c))
        except OSError:
            continue
        if chave in _cache_assin:
            resultado[c] = _cache_assin[chave]
        else:
            pendentes.append((c, chave))
    for i in range(0, len(pendentes), 30):
        lote = pendentes[i:i + 30]
        lista = ",".join("'" + c.replace("'", "''") + "'" for c, _ in lote)
        dados = saude.ps_json(
            "@(" + lista + ") | ForEach-Object { $s = Get-AuthenticodeSignature -LiteralPath $_ "
            "-ErrorAction SilentlyContinue; [pscustomobject]@{ Caminho=$_; Status=$s.Status.ToString(); "
            "Assinante=$s.SignerCertificate.Subject } }", timeout=120)
        por = {d.get("Caminho"): d for d in dados}
        for c, chave in lote:
            d = por.get(c)
            val = ((d.get("Status") or "Unknown"), _cn(d.get("Assinante"))) if d else ("Unknown", "")
            _cache_assin[chave] = val
            resultado[c] = val
    return resultado


# ---------- varredura ----------
def varrer(cfg, amostra_seg=2):
    limite = cfg.get("limite_cpu", 60)
    ignorar = [i.lower() for i in cfg.get("ignorar", [])]
    achados, cands = [], []
    ignorados = assinados = 0

    def ignorado(caminho):
        return any(i in caminho for i in ignorar)

    def novo(nivel, tipo, texto, **extra):
        a = {"nivel": nivel, "tipo": tipo, "texto": texto, "nome": "", "pid": None,
             "exe": "", "assinatura": "", "raiz": "", "valor": ""}
        a.update(extra)
        sufixo = hashlib.md5(texto.encode("utf-8", "ignore")).hexdigest()[:8]
        a["chave"] = f"{tipo}:{a['pid'] or a['valor'] or a['nome']}:{sufixo}"
        achados.append(a)

    # processos
    procs = []
    for p in psutil.process_iter(["pid", "name", "exe", "cmdline"]):
        try:
            p.cpu_percent(None)
            procs.append(p)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    time.sleep(amostra_seg)

    for p in procs:
        try:
            nome = p.info.get("name") or ""
            exe = p.info.get("exe") or ""
            exe_l = exe.lower()
            cmd = " ".join(p.info.get("cmdline") or []).lower()
            cpu = p.cpu_percent(None)
            base = {"nome": nome, "pid": p.pid, "exe": exe}
            ident = f"{nome} (PID {p.pid})"

            if any(n in nome.lower() for n in NOMES_SUSPEITOS):
                novo("ALTO", "processo", f"Nome de minerador conhecido: {ident} -> {exe}", **base)
            if any(k in cmd for k in PALAVRAS_CMD):
                novo("ALTO", "processo", f"Linha de comando de mineração: {ident}", **base)

            if exe_l and ignorado(exe_l):
                ignorados += 1
                continue
            if cpu >= limite:
                cands.append({"tipo": "processo", "motivo": "cpu", **base,
                              "texto": f"CPU alta ({cpu:.0f}% de um núcleo): {ident} -> {exe}"})
            if exe_l and any(s in exe_l for s in PASTAS_SUSPEITAS):
                cands.append({"tipo": "processo", "motivo": "pasta", **base,
                              "texto": f"Rodando de pasta incomum: {ident} -> {exe}"})
        except (psutil.Error, KeyError):
            continue

    # rede
    try:
        for c in psutil.net_connections(kind="inet"):
            if c.raddr and c.status == "ESTABLISHED" and c.raddr.port in PORTAS_POOL:
                nome, exe = "?", ""
                try:
                    pr = psutil.Process(c.pid)
                    nome, exe = pr.name(), pr.exe()
                except psutil.Error:
                    pass
                novo("MEDIO", "rede", f"Conexão em porta de pool: {nome} (PID {c.pid}) -> "
                                      f"{c.raddr.ip}:{c.raddr.port}", nome=nome, pid=c.pid, exe=exe)
    except psutil.AccessDenied:
        novo("BAIXO", "aviso", "Sem permissão para ler conexões de rede. Rode como administrador.")

    # inicializacao
    if winreg:
        for rotulo, raiz in (("HKCU", winreg.HKEY_CURRENT_USER), ("HKLM", winreg.HKEY_LOCAL_MACHINE)):
            try:
                with winreg.OpenKey(raiz, RUN) as k:
                    i = 0
                    while True:
                        nome, valor, _ = winreg.EnumValue(k, i)
                        i += 1
                        cmd = str(valor)
                        baixo = cmd.lower()
                        exe = exe_do_comando(cmd)
                        base = {"tipo": "inicio", "nome": nome, "exe": exe, "raiz": rotulo, "valor": nome}
                        if any(n in baixo for n in NOMES_SUSPEITOS):
                            novo("ALTO", "inicio", f"Inicialização com nome de minerador: {nome} -> {cmd}",
                                 **{k2: v for k2, v in base.items() if k2 != "tipo"})
                        elif any(s in baixo for s in PASTAS_SUSPEITAS) and not ignorado(baixo):
                            cands.append({**base, "motivo": "pasta",
                                          "texto": f"Inicia com o Windows: {nome} -> {cmd}"})
            except OSError:
                pass

    # tarefas agendadas
    try:
        saida = subprocess.run(["schtasks", "/query", "/fo", "csv", "/v"], capture_output=True,
                               text=True, errors="ignore",
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                               timeout=10).stdout
        for linha in saida.splitlines():
            baixo = linha.lower()
            if any(n in baixo for n in NOMES_SUSPEITOS) or any(k in baixo for k in PALAVRAS_CMD):
                novo("ALTO", "tarefa", f"Tarefa agendada suspeita: {linha[:180]}")
    except (OSError, subprocess.TimeoutExpired):
        pass

    # assinatura digital decide o nivel dos candidatos
    sigs = assinaturas([c["exe"] for c in cands if c["exe"]])
    for c in cands:
        st, quem = sigs.get(c["exe"], ("Unknown", ""))
        campos = {k: c[k] for k in ("nome", "pid", "exe", "raiz", "valor") if k in c}
        campos["assinatura"] = st + (f" ({quem})" if quem else "")
        texto, motivo = c["texto"], c["motivo"]
        if st == "HashMismatch":
            novo("ALTO", c["tipo"], texto + " — arquivo alterado depois de assinado", **campos)
        elif st == "Valid":
            if motivo == "pasta" and cfg.get("ignorar_assinados", True):
                assinados += 1
                continue
            novo("BAIXO", c["tipo"], texto + f", assinado por {quem}", **campos)
        elif st == "NotSigned" and motivo == "pasta":
            novo("MEDIO", c["tipo"], texto + ", sem assinatura digital", **campos)
        elif st == "NotTrusted":
            novo("MEDIO", c["tipo"], texto + ", assinatura não confiável", **campos)
        else:
            novo("MEDIO" if motivo == "cpu" else "BAIXO", c["tipo"], texto, **campos)

    ordem = {"ALTO": 0, "MEDIO": 1, "BAIXO": 2}
    achados.sort(key=lambda a: ordem[a["nivel"]])
    with _ultimos_lock:
        ULTIMOS.clear()
        ULTIMOS.update({a["chave"]: a for a in achados})
    return {"hora": time.strftime("%d/%m/%Y %H:%M:%S"), "achados": achados,
            "ignorados": ignorados, "assinados": assinados}


# ---------- VirusTotal ----------
def sha256(caminho):
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1024 * 1024), b""):
            h.update(bloco)
    return h.hexdigest()


def consultar_vt(caminho, chave_api):
    if not chave_api:
        raise ValueError("Cadastre sua chave do VirusTotal na aba Configurações.")
    if not caminho or not os.path.isfile(caminho):
        raise ValueError("Arquivo não encontrado.")
    h = sha256(caminho)
    link = f"https://www.virustotal.com/gui/file/{h}"
    req = urllib.request.Request(f"https://www.virustotal.com/api/v3/files/{h}",
                                 headers={"x-apikey": chave_api})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            dados = json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return {"encontrado": False, "hash": h, "link": link}
        if e.code in (401, 403):
            raise ValueError("Chave do VirusTotal inválida.")
        if e.code == 429:
            raise ValueError("Limite de consultas do VirusTotal atingido. Tente em alguns minutos.")
        raise ValueError(f"VirusTotal respondeu com erro {e.code}.")
    except (urllib.error.URLError, TimeoutError):
        raise ValueError("Sem conexão com o VirusTotal.")
    at = dados["data"]["attributes"]
    est = at.get("last_analysis_stats", {})
    return {"encontrado": True, "hash": h, "link": link,
            "malicioso": est.get("malicious", 0), "suspeito": est.get("suspicious", 0),
            "limpo": est.get("harmless", 0) + est.get("undetected", 0),
            "nome": at.get("meaningful_name", "")}


def obter_ultimo(chave):
    """Acesso seguro a um achado da ultima varredura (thread-safe)."""
    with _ultimos_lock:
        return ULTIMOS.get(chave)


# ---------- acoes sobre achados ----------
def abrir_pasta(f):
    exe = f.get("exe")
    if not exe or not os.path.isfile(exe):
        raise ValueError("Arquivo não encontrado.")
    if os.name != "nt":
        raise ValueError("Disponível só no Windows.")
    subprocess.Popen(["explorer", f"/select,{exe}"])
    return "Pasta aberta no Explorer."


def encerrar(f):
    pid = f.get("pid")
    if not pid:
        raise ValueError("Este item não é um processo.")
    if pid == os.getpid():
        raise ValueError("Não dá para encerrar o próprio painel.")
    p = psutil.Process(pid)
    nome = p.name()
    if nome.lower() in PROTEGIDOS or pid in (0, 4):
        raise ValueError("É um processo do sistema, não é seguro encerrar.")
    if f.get("exe") and (p.exe() or "").lower() != f["exe"].lower():
        raise ValueError("O processo mudou desde a varredura. Faça uma nova varredura.")
    p.terminate()
    try:
        p.wait(3)
    except psutil.TimeoutExpired:
        p.kill()
    return f"Processo {nome} encerrado."


def desativar_inicio(f):
    if f.get("tipo") != "inicio" or not winreg:
        raise ValueError("Disponível só para itens de inicialização no Windows.")
    raiz = {"HKCU": winreg.HKEY_CURRENT_USER, "HKLM": winreg.HKEY_LOCAL_MACHINE}[f["raiz"]]
    with winreg.OpenKey(raiz, RUN, 0, winreg.KEY_SET_VALUE | winreg.KEY_QUERY_VALUE) as k:
        comando, _ = winreg.QueryValueEx(k, f["valor"])
        winreg.DeleteValue(k, f["valor"])
    return f"Removido da inicialização: {f['valor']}. Comando anterior: {comando}"
