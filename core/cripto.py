"""
Criptografia de dados sensiveis (baseada no padrao AmTechBot).
Usa criptografia simetrica autenticada (Fernet/AES-128 CBC + HMAC-SHA256)
para cifrar dados, com a chave mestre derivada via Argon2id + salt + pepper.

Fluxo:
  - Pepper: valor fixo secreto armazenado em core/pepper.key (permissao 600).
  - Salt: valor aleatorio gerado por operacao, armazenado junto aos dados.
  - Argon2id: deriva a chave mestre a partir de pepper + salt.
  - Fernet: cifra/descifra os dados reais com a chave derivada.

Assim, mesmo que o banco/config.json seja roubado, sem o pepper.key nao e
possivel derivar a chave e descriptografar nada.
"""
import os
import base64

from cryptography.fernet import Fernet, InvalidToken
from argon2.low_level import hash_secret_raw, Type

# ---------------------------------------------------------------------------
# Caminhos
# ---------------------------------------------------------------------------
from core import caminhos

_CAMINHO_PEPPER = os.path.join(caminhos.dados(), "pepper.key")

_CIPHER = None  # sera definido por iniciar()

# Parametros Argon2id
_ARGON_TIME_COST = 3      # numero de iteracoes
_ARGON_MEMORY_COST = 65536  # 64 MiB
_ARGON_PARALLELISM = 4    # threads
_ARGON_KEY_LEN = 32       # 256 bits


def _carregar_ou_gerar_pepper() -> bytes:
    """Carrega o pepper existente ou gera um novo (32 bytes aleatorios)."""
    if os.path.exists(_CAMINHO_PEPPER):
        with open(_CAMINHO_PEPPER, "rb") as f:
            return f.read()
    pepper = os.urandom(32)
    try:
        with open(_CAMINHO_PEPPER, "wb") as f:
            f.write(pepper)
        os.chmod(_CAMINHO_PEPPER, 0o600)
    except OSError:
        pass  # sem permissao, continua sem persistir
    return pepper


def _derivar_chave(salt: bytes) -> bytes:
    """Deriva uma chave de 256 bits via Argon2id (pepper + salt)."""
    pepper = _carregar_ou_gerar_pepper()
    return hash_secret_raw(
        secret=pepper,
        salt=salt,
        time_cost=_ARGON_TIME_COST,
        memory_cost=_ARGON_MEMORY_COST,
        parallelism=_ARGON_PARALLELISM,
        hash_len=_ARGON_KEY_LEN,
        type=Type.ID,
    )


def _fernet_de_chave(chave_derivada: bytes) -> Fernet:
    """Converte uma chave derivada (32 bytes) em uma chave Fernet valida (urlsafe base64)."""
    return Fernet(base64.urlsafe_b64encode(chave_derivada))


def iniciar():
    """Inicializa a criptografia. Gera/carrega o pepper."""
    global _CIPHER
    # _CIPHER nao eh um objeto unico: cada operacao deriva sua propria chave
    # com o salt correspondente. Aqui apenas garantimos que o pepper existe.
    _carregar_ou_gerar_pepper()


def criptografar(texto: str) -> str:
    """
    Cifra uma string.
    Retorna: base64(salt + fernet_token) ou texto vazio se nao inicializado.
    """
    if texto is None:
        return ""
    iniciar()
    salt = os.urandom(16)
    chave = _derivar_chave(salt)
    f = _fernet_de_chave(chave)
    token = f.encrypt(texto.encode("utf-8"))
    return base64.urlsafe_b64encode(salt + token).decode("ascii")


def descriptografar(token_b64: str) -> str:
    """
    Descifra uma string em base64.
    Retorna o original se falhar (compatibilidade com codigo antigo).
    """
    if not token_b64 or not isinstance(token_b64, str):
        return token_b64
    iniciar()
    try:
        dados = base64.urlsafe_b64decode(token_b64.encode("ascii"))
        salt = dados[:16]
        token = dados[16:]
        chave = _derivar_chave(salt)
        f = _fernet_de_chave(chave)
        return f.decrypt(token).decode("utf-8")
    except (InvalidToken, ValueError, Exception):
        # Em caso de falha na descricacao, NAO devolve o texto cifrado como
        # se fosse texto puro (evita vazamento de dados). Retorna vazio.
        return ""


def esta_criptografado(valor: str) -> bool:
    """Verifica se um valor parece estar cifrado (base64 valido e longo o suficiente)."""
    if not valor or not isinstance(valor, str):
        return False
    try:
        dados = base64.urlsafe_b64decode(valor.encode("ascii"))
        return len(dados) >= 80  # salt(16) + token Fernet(min ~88)
    except Exception:
        return False
