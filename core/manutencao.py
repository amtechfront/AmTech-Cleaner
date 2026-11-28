"""Tarefas de manutencao do Windows (lista fixa), executadas em segundo plano
com a saida acompanhada ao vivo. Nada digitado pelo usuario vira comando."""
import codecs
import collections
import os
import re
import shutil
import subprocess
import threading
import time
import uuid

import psutil

IS_WIN = os.name == "nt"
CRIAR = getattr(subprocess, "CREATE_NO_WINDOW", 0)
SISTEMA = os.environ.get("SystemRoot", r"C:\Windows")
DRIVE = os.environ.get("SystemDrive", "C:")
# ---------------- callback de termino ----------------
_AO_TERMINAR = None   # funcao(job) definida pelo servidor


def definir_ao_terminar(callback):
    """Registra callback chamado quando um job termina. Substitui atribuição direta ao atributo."""
    global _AO_TERMINAR
    _AO_TERMINAR = callback


def s32(nome):
    return os.path.join(SISTEMA, "System32", nome)


PS = s32(r"WindowsPowerShell\v1.0\powershell.exe")
IPCONFIG, NETSH, NET = s32("ipconfig.exe"), s32("netsh.exe"), s32("net.exe")
MRT = s32("mrt.exe")
MRT_LOG = os.path.join(SISTEMA, "debug", "mrt.log")

CATALOGO = [
    # ---------------- Rede ----------------
    {"id": "dns_limpar", "categoria": "Rede", "nome": "Limpar cache de DNS",
     "descricao": "Resolve sites que não abrem, ou que abrem o endereço errado, depois de mudanças na rede.",
     "duracao": "poucos segundos", "admin": True, "risco": "baixo", "enc": "oem",
     "passos": [[IPCONFIG, "/flushdns"]]},
    {"id": "ip_renovar", "categoria": "Rede", "nome": "Renovar o endereço IP",
     "descricao": "Solta e pede um IP novo ao roteador. Ajuda quando está conectado mas sem internet.",
     "duracao": "10 a 30 segundos", "admin": True, "risco": "baixo", "enc": "oem",
     "confirmar": "A internet cai por alguns segundos. Continuar?",
     "passos": [[IPCONFIG, "/release"], [IPCONFIG, "/renew"]]},
    {"id": "rede_resetar", "categoria": "Rede", "nome": "Redefinir a rede do Windows",
     "descricao": "Restaura o Winsock e a pilha TCP/IP. Use quando a internet continua com problema mesmo "
                  "depois de limpar o DNS e renovar o IP.",
     "duracao": "poucos segundos", "admin": True, "risco": "medio", "reinicia": True, "enc": "oem",
     "confirmar": "Isso redefine a configuração de rede do Windows. Um IP fixo configurado à mão pode ser "
                  "perdido, e é preciso reiniciar o PC depois. Continuar?",
     "passos": [[NETSH, "winsock", "reset"], [NETSH, "int", "ip", "reset"]]},

    # ---------------- Reparo do Windows ----------------
    {"id": "sfc", "categoria": "Reparo do Windows", "nome": "Verificar arquivos do Windows (SFC)",
     "descricao": "Procura arquivos do sistema corrompidos e repara os que puder.",
     "duracao": "10 a 30 minutos", "admin": True, "risco": "baixo", "enc": "utf16", "percentual": True,
     "cancelavel": True, "confirmar": "Pode levar de 10 a 30 minutos. Dá para continuar usando o PC, "
                                      "mas ele pode ficar mais lento. Continuar?",
     "passos": [[s32("sfc.exe"), "/scannow"]]},
    {"id": "dism", "categoria": "Reparo do Windows", "nome": "Reparar a imagem do Windows (DISM)",
     "descricao": "Conserta a base que o SFC usa para reparar. Rode antes do SFC se ele disser que não "
                  "conseguiu reparar alguns arquivos.",
     "duracao": "10 a 40 minutos", "admin": True, "risco": "baixo", "enc": "oem", "percentual": True,
     "cancelavel": True, "confirmar": "Precisa de internet e pode levar bastante tempo. Continuar?",
     "passos": [[s32("dism.exe"), "/Online", "/Cleanup-Image", "/RestoreHealth"]]},
    {"id": "chkdsk", "categoria": "Reparo do Windows", "nome": "Verificar o disco (CHKDSK)",
     "descricao": "Procura erros no sistema de arquivos do disco principal, sem alterar nada.",
     "duracao": "5 a 20 minutos", "admin": True, "risco": "baixo", "enc": "oem", "percentual": True,
     "cancelavel": True, "passos": [[s32("chkdsk.exe"), DRIVE, "/scan"]]},
    {"id": "mem_diag", "categoria": "Reparo do Windows", "nome": "Testar a memória RAM",
     "descricao": "Abre o Diagnóstico de Memória do Windows. Ele pede para reiniciar o PC e testa a RAM "
                  "antes de o Windows carregar.",
     "duracao": "reinício + 10 a 20 min", "admin": True, "risco": "baixo", "tipo": "abrir",
     "confirmar": "O Windows vai oferecer reiniciar o PC para testar a memória. Salve seu trabalho antes. "
                  "Abrir a ferramenta?",
     "abrir": [s32("mdsched.exe")], "requer": s32("mdsched.exe")},

    # ---------------- Atualizações ----------------
    {"id": "winget_listar", "categoria": "Atualizações", "nome": "Ver programas desatualizados",
     "descricao": "Lista os programas que têm versão nova disponível pelo winget. Não instala nada.",
     "duracao": "10 a 30 segundos", "admin": False, "risco": "baixo", "enc": "utf8", "requer": "winget",
     "passos": [["{winget}", "upgrade", "--accept-source-agreements"]]},
    {"id": "winget_todos", "categoria": "Atualizações", "nome": "Atualizar todos os programas (winget)",
     "descricao": "Atualiza de uma vez tudo o que o winget encontrar com versão nova.",
     "duracao": "2 a 30 minutos", "admin": True, "risco": "medio", "enc": "utf8", "requer": "winget",
     "tolera": True, "cancelavel": True,
     "confirmar": "Atualiza todos os programas com versão nova. Programas abertos podem ser fechados no "
                  "processo. Salve seu trabalho antes. Continuar?",
     "passos": [["{winget}", "upgrade", "--all", "--silent", "--accept-package-agreements",
                 "--accept-source-agreements"]]},
    {"id": "wu_abrir", "categoria": "Atualizações", "nome": "Abrir o Windows Update",
     "descricao": "Abre a tela de atualizações do Windows para buscar e instalar.",
     "duracao": "imediato", "admin": False, "risco": "baixo", "tipo": "abrir", "uri": "ms-settings:windowsupdate"},
    {"id": "wu_reparar", "categoria": "Atualizações", "nome": "Reparar o cache do Windows Update",
     "descricao": "Apaga os arquivos baixados de atualizações com problema e reinicia os serviços. "
                  "O Windows baixa de novo o que precisar.",
     "duracao": "1 a 2 minutos", "admin": True, "risco": "medio", "enc": "oem",
     "confirmar": "Os serviços de atualização são parados por um instante e o cache de downloads é apagado. "
                  "Continuar?",
     "passos": [([NET, "stop", "wuauserv"], True), ([NET, "stop", "bits"], True),
                [PS, "-NoProfile", "-NonInteractive", "-Command",
                 'Remove-Item -Path "$env:windir\\\\SoftwareDistribution\\\\Download\\\\*" -Recurse -Force '
                 '-ErrorAction SilentlyContinue'],
                [NET, "start", "bits"], [NET, "start", "wuauserv"]]},

    # ---------------- Segurança ----------------
    {"id": "mrt_abrir", "categoria": "Segurança", "nome": "Abrir o MRT (ferramenta de remoção da Microsoft)",
     "descricao": "Abre a interface do MRT para você escolher verificação rápida, completa ou personalizada. "
                  "Complementa o antivírus, não substitui.",
     "duracao": "imediato", "admin": True, "risco": "baixo", "tipo": "abrir", "abrir": [MRT], "requer": MRT},
    {"id": "mrt_rapida", "categoria": "Segurança", "nome": "MRT: verificação rápida (só detectar)",
     "descricao": "Roda o MRT sem janela e só detecta, sem remover nada. Mostra o final do log ao terminar.",
     "duracao": "1 a 5 minutos", "admin": True, "risco": "baixo", "enc": "oem", "requer": MRT,
     "cancelavel": True, "log_final": MRT_LOG, "passos": [[MRT, "/Q", "/N"]]},
    {"id": "mrt_completa", "categoria": "Segurança", "nome": "MRT: verificação completa (só detectar)",
     "descricao": "Força uma verificação completa do MRT, sem remover nada. Demora bastante.",
     "duracao": "30 minutos a 2 horas", "admin": True, "risco": "baixo", "enc": "oem", "requer": MRT,
     "cancelavel": True, "log_final": MRT_LOG, "passos": [[MRT, "/Q", "/N", "/F"]],
     "confirmar": "A verificação completa pode levar de 30 minutos a 2 horas. Continuar?"},
    {"id": "defender_completa", "categoria": "Segurança", "nome": "Verificação completa do Defender",
     "descricao": "Examina todos os arquivos com o Windows Defender. Pode ficar rodando enquanto você usa o PC.",
     "duracao": "30 minutos a várias horas", "admin": True, "risco": "baixo", "enc": "utf8",
     "confirmar": "A verificação completa pode demorar horas e não dá para cancelar por aqui. Continuar?",
     "passos": [[PS, "-NoProfile", "-NonInteractive", "-Command",
                 "[Console]::OutputEncoding=[Text.Encoding]::UTF8; Start-MpScan -ScanType FullScan; "
                 "'Verificação completa concluída.'"]]},

    # ---------------- Disco e desempenho ----------------
    {"id": "otimizar", "categoria": "Disco e desempenho", "nome": "Otimizar o disco (TRIM ou desfragmentar)",
     "descricao": "O Windows escolhe o certo para o tipo de disco: TRIM no SSD, desfragmentação no HD.",
     "duracao": "1 a 15 minutos", "admin": True, "risco": "baixo", "enc": "oem", "percentual": True,
     "cancelavel": True, "passos": [[s32("defrag.exe"), DRIVE, "/O", "/U", "/V"]]},
    {"id": "cleanmgr_abrir", "categoria": "Disco e desempenho", "nome": "Abrir a Limpeza de Disco do Windows",
     "descricao": "Abre a ferramenta clássica, que também limpa arquivos de atualização antigos.",
     "duracao": "imediato", "admin": False, "risco": "baixo", "tipo": "abrir",
     "abrir": [s32("cleanmgr.exe")], "requer": s32("cleanmgr.exe")},

    # ---------------- Sistema ----------------
    {"id": "explorer_reiniciar", "categoria": "Sistema", "nome": "Reiniciar o Explorer",
     "descricao": "Resolve barra de tarefas travada, ícones sumidos ou menu Iniciar sem responder.",
     "duracao": "poucos segundos", "admin": False, "risco": "baixo", "enc": "oem",
     "confirmar": "A barra de tarefas e os ícones somem por alguns segundos e voltam sozinhos. "
                  "Janelas de pastas abertas fecham. Continuar?",
     "passos": [[s32("taskkill.exe"), "/f", "/im", "explorer.exe"]]},
    {"id": "loja_limpar", "categoria": "Sistema", "nome": "Limpar o cache da Microsoft Store",
     "descricao": "Resolve a Loja que não abre ou não baixa. Ela abre sozinha quando termina.",
     "duracao": "alguns segundos", "admin": False, "risco": "baixo", "tipo": "abrir",
     "abrir": [s32("wsreset.exe")], "requer": s32("wsreset.exe")},
]
POR_ID = {t["id"]: t for t in CATALOGO}

SPINNER = re.compile(r"^[\\s\\-\\\\|/]*$")
PERCENT = re.compile(r"(\d{1,3})(?:[.,]\d+)?\s*%")


# ---------------- disponibilidade ----------------
def _disponivel(t):
    if not IS_WIN:
        return False, "Disponível só no Windows."
    req = t.get("requer")
    if req == "winget":
        if not shutil.which("winget"):
            return False, "winget não encontrado. Instale o 'Instalador de Aplicativo' pela Microsoft Store."
    elif req and not os.path.isfile(req):
        return False, "Não encontrado neste Windows."
    return True, ""


def _publica(t):
    ok, motivo = _disponivel(t)
    return {"id": t["id"], "categoria": t["categoria"], "nome": t["nome"], "descricao": t["descricao"],
            "duracao": t["duracao"], "admin": t["admin"], "risco": t["risco"],
            "reinicia": bool(t.get("reinicia")), "confirmar": t.get("confirmar", ""),
            "tipo": t.get("tipo", "tarefa"), "cancelavel": bool(t.get("cancelavel")),
            "disponivel": ok, "motivo": motivo}


# ---------------- job ----------------
class Job:
    def __init__(self, tarefa):
        self.id = uuid.uuid4().hex[:8]
        self.tarefa = tarefa
        self.inicio = time.time()
        self.fim = None
        self.estado = "rodando"
        self.codigo = None
        self.percent = None
        self.passo = 0
        self.linhas = collections.deque(maxlen=500)
        self.parcial = ""
        self.reescrever = False
        self.proc = None
        self.cancelado = False

    def saida(self):
        return "\n".join(list(self.linhas) + ([self.parcial] if self.parcial else []))

    def dicionario(self):
        t = self.tarefa
        return {"id": self.id, "tarefa_id": t["id"], "nome": t["nome"], "estado": self.estado,
                "codigo": self.codigo, "percent": self.percent, "passo": self.passo,
                "total_passos": len(t.get("passos", [])),
                "duracao": round((self.fim or time.time()) - self.inicio),
                "saida": self.saida()[-30000:], "cancelavel": bool(t.get("cancelavel")),
                "reinicia": bool(t.get("reinicia"))}


_trava = threading.Lock()
ATIVO = None
ULTIMO = None


def ativo():
    return ATIVO is not None and ATIVO.estado == "rodando"


def _commit(job):
    linha = job.parcial.rstrip()[:400]
    if linha and not SPINNER.fullmatch(linha):
        job.linhas.append(linha)
    job.parcial = ""
    job.reescrever = False


def _alimentar(job, texto):
    """Mini terminal: entende \\r (reescrever a linha) e \\b (apagar), como o console."""
    for ch in texto:
        if ch == "\n":
            _commit(job)
        elif ch == "\r":
            job.reescrever = True
        elif ch == "\b":
            job.parcial = job.parcial[:-1]
        elif ch == "\t" or ord(ch) >= 32:
            if job.reescrever:
                job.parcial, job.reescrever = "", False
            job.parcial += ch
    if job.tarefa.get("percentual"):
        base = job.parcial or (job.linhas[-1] if job.linhas else "")
        achados = [int(x) for x in PERCENT.findall(base) if int(x) <= 100]
        if achados:
            job.percent = achados[-1]


def _enc(nome):
    if nome == "utf16":
        return "utf-16-le"
    if nome == "utf8":
        return "utf-8"
    try:
        import ctypes
        return f"cp{ctypes.windll.kernel32.GetOEMCP()}"
    except Exception:
        return "cp850"


def _resolver(argv):
    return [shutil.which("winget") or "winget" if a == "{winget}" else a for a in argv]


def _tail(caminho, linhas=18):
    try:
        with open(caminho, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 6000))
            bruto = f.read()
    except OSError:
        return ""
    try:
        txt = bruto.decode("mbcs")
    except LookupError:
        txt = bruto.decode("latin-1", "replace")
    return "\n".join(l.rstrip() for l in txt.splitlines()[-linhas:] if l.strip())


def _matar(proc):
    try:
        p = psutil.Process(proc.pid)
        for filho in p.children(recursive=True):
            filho.kill()
        p.kill()
    except psutil.Error:
        pass


def _executar(job):
    global ATIVO
    t = job.tarefa
    falhou = None
    try:
        for i, passo in enumerate(t["passos"], 1):
            argv, tolera = passo if isinstance(passo, tuple) else (passo, False)
            argv = _resolver(argv)
            if job.cancelado:
                break
            job.passo = i
            mostrar = f"> {os.path.basename(argv[0])} {' '.join(argv[1:])}"[:140]
            _alimentar(job, f"{mostrar}\n")
            timeout_seg = t.get("timeout", 0) or 0  # 0 = sem timeout
            inicio_passos = time.time()
            proc = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    stdin=subprocess.DEVNULL, creationflags=CRIAR)
            job.proc = proc
            dec = codecs.getincrementaldecoder(_enc(t.get("enc", "oem")))("replace")
            while True:
                # verifica timeout
                if timeout_seg > 0 and (time.time() - inicio_passos) > timeout_seg:
                    try:
                        proc.kill()
                    except Exception:
                        pass
                    _alimentar(job, f"\nTimeout: passo excedeu {timeout_seg}s\n")
                    falhou = -1
                    break
                try:
                    dados = os.read(proc.stdout.fileno(), 4096)
                except OSError:
                    break
                if not dados:
                    break
                _alimentar(job, dec.decode(dados))
            if falhou == -1:
                _commit(job)
                break
            _alimentar(job, dec.decode(b"", final=True))
            codigo = proc.wait()
            _commit(job)
            if job.cancelado:
                break
            if codigo != 0 and not tolera:
                falhou = codigo
                break
        if t.get("log_final") and not job.cancelado:
            trecho = _tail(t["log_final"])
            if trecho:
                _alimentar(job, "\n--- final do log (mrt.log) ---\n" + trecho + "\n")
        _commit(job)
        if job.cancelado:
            job.estado = "cancelado"
        elif falhou is not None:
            job.codigo = falhou
            job.estado = "avisos" if t.get("tolera") else "falhou"
        else:
            job.codigo, job.estado = 0, "concluido"
    except Exception as e:
        _alimentar(job, f"\nErro: {e}\n")
        _commit(job)
        job.estado = "falhou"
    finally:
        job.fim = time.time()
        if _AO_TERMINAR:
            try:
                _AO_TERMINAR(job)
            except Exception:
                pass


def _abrir(t):
    if t.get("uri"):
        os.startfile(t["uri"])          # so existe no Windows
    else:
        subprocess.Popen(t["abrir"])


# ---------------- API do modulo ----------------
def listar():
    return [_publica(t) for t in CATALOGO]


def job_atual():
    return ULTIMO.dicionario() if ULTIMO else None


def iniciar(tid, eh_admin):
    global ATIVO, ULTIMO
    t = POR_ID.get(tid)
    if not t:
        raise ValueError("Tarefa desconhecida.")
    ok, motivo = _disponivel(t)
    if not ok:
        raise ValueError(motivo)
    if t["admin"] and not eh_admin:
        raise ValueError("Abra o AmTech Cleaner como administrador para executar esta tarefa.")
    if t.get("tipo") == "abrir":
        _abrir(t)
        return None
    with _trava:
        if ativo():
            raise ValueError(f"Já existe uma tarefa em andamento: {ATIVO.tarefa['nome']}. "
                             "Espere terminar ou cancele.")
        job = Job(t)
        ATIVO = ULTIMO = job
    threading.Thread(target=_executar, args=(job,), daemon=True).start()
    return job


def cancelar():
    if not ativo():
        raise ValueError("Nenhuma tarefa em andamento.")
    if not ATIVO.tarefa.get("cancelavel"):
        raise ValueError("Esta tarefa não pode ser cancelada por aqui.")
    ATIVO.cancelado = True
    if ATIVO.proc:
        _matar(ATIVO.proc)
