"""Limpeza de arquivos temporarios e lista das pastas maiores."""
import os
import threading
import time

from core import config

# IDADE_MIN padrão (24 horas) - pode ser sobrescrito por config.json
IDADE_MIN_PADRAO = 24 * 3600


def _idade_min_segundos():
    """Retorna a idade mínima em segundos, lida do config.json."""
    try:
        horas = config.carregar().get("idade_min_horas", 24)
        return max(1, int(horas)) * 3600
    except Exception:
        return IDADE_MIN_PADRAO

# Tokens de confirmacao para limpeza (duas etapas: calcular -> confirmar -> executar)
_confirmacao_lock = threading.Lock()
_confirmacoes = {}  # token -> timestamp
_TTL_CONFIRMACAO = 5 * 60  # 5 minutos


def _gerar_token_confirmacao():
    import secrets
    tok = secrets.token_urlsafe(24)
    with _confirmacao_lock:
        _confirmacoes[tok] = time.time()
    return tok


def _validar_confirmacao(token):
    agora = time.time()
    with _confirmacao_lock:
        expirados = [t for t, ts in _confirmacoes.items() if agora - ts > _TTL_CONFIRMACAO]
        for t in expirados:
            del _confirmacoes[t]
        if not token or token not in _confirmacoes:
            return False
        del _confirmacoes[token]
        return True


def locais():
    lista = []

    def add(nome, caminho):
        if caminho and os.path.isdir(caminho):
            real = os.path.realpath(caminho)
            if all(real != os.path.realpath(x["caminho"]) for x in lista):
                lista.append({"nome": nome, "caminho": caminho})

    add("Temporarios do usuario", os.environ.get("TEMP"))
    add("Temporarios do Windows", os.path.join(os.environ.get("SystemRoot", "C:\\Windows"), "Temp"))
    local = os.environ.get("LOCALAPPDATA", "")
    if local:
        add("Relatorios de falha", os.path.join(local, "CrashDumps"))
        add("Cache de sombras da GPU", os.path.join(local, "D3DSCache"))
    return lista


def _junction(caminho):
    return getattr(os.path, "isjunction", lambda p: False)(caminho)


def _arquivos(raiz):
    """Percorre sem seguir links nem junctions. Devolve (caminho, tamanho, mtime)."""
    pilha = [raiz]
    while pilha:
        atual = pilha.pop()
        try:
            it = os.scandir(atual)
        except OSError:
            continue
        with it:
            for e in it:
                try:
                    if e.is_symlink() or _junction(e.path):
                        continue
                    if e.is_dir(follow_symlinks=False):
                        pilha.append(e.path)
                    elif e.is_file(follow_symlinks=False):
                        st = e.stat(follow_symlinks=False)
                        yield e.path, st.st_size, st.st_mtime
                except OSError:
                    continue


def calcular(lista=None):
    agora = time.time()
    idade_min = _idade_min_segundos()
    saida = []
    for loc in (lista if lista is not None else locais()):
        total = removivel = n = 0
        for _, tam, mt in _arquivos(loc["caminho"]):
            total += tam
            if agora - mt > idade_min:
                removivel += tam
                n += 1
        saida.append({**loc, "total": total, "removivel": removivel, "arquivos": n})
    return saida


def executar(lista=None):
    agora = time.time()
    idade_min = _idade_min_segundos()
    liberado = apagados = falhas = 0
    for loc in (lista if lista is not None else locais()):
        for caminho, tam, mt in list(_arquivos(loc["caminho"])):
            if agora - mt <= idade_min:
                continue
            try:
                os.remove(caminho)
                liberado += tam
                apagados += 1
            except OSError:
                falhas += 1   # arquivo em uso, normal
    return {"liberado": liberado, "apagados": apagados, "falhas": falhas}


def executar_confirmado(token, lista=None):
    """Executa limpeza apenas se o token de confirmacao for valido (duas etapas)."""
    if not _validar_confirmacao(token):
        raise ValueError("Token de confirmacao invalido ou expirado. Gere um novo em /api/limpeza.")
    return executar(lista)


def pastas_maiores(raiz=None, n=10, limite_seg=40):
    raiz = raiz or os.path.expanduser("~")
    fim = time.time() + limite_seg
    parcial, res = False, []
    try:
        entradas = [e for e in os.scandir(raiz)
                    if e.is_dir(follow_symlinks=False) and not _junction(e.path)]
    except OSError:
        entradas = []
    for e in entradas:
        total = 0
        for _, tam, _ in _arquivos(e.path):
            total += tam
            if time.time() > fim:
                parcial = True
                break
        res.append({"nome": e.name, "caminho": e.path, "tamanho": total})
        if parcial:
            break
    res.sort(key=lambda x: x["tamanho"], reverse=True)
    return {"raiz": raiz, "pastas": res[:n], "parcial": parcial}
