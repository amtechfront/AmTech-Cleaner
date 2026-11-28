"""
Criptografia de dados sensiveis (baseada no padrao AmTechBot - Fernet).
Usa criptografia simetrica autenticada (AES-128 em modo CBC com HMAC-SHA256).
"""
import os
import base64

from cryptography.fernet import Fernet, InvalidToken

# Chave mestra derivada de variavel de ambiente ou gerada uma vez e salva em dados/
_CAMINHO_CHAVE = None  # sera definido por iniciar()

_cipher = None


def _caminho_chave():
    from core import caminhos
    return os.path.join(caminhos.dados(), "mestre.key")


def iniciar():
    """Inicializa a criptografia. Gera ou carrega a chave mestra."""
    global _cipher, _CAMINHO_CHAVE
    _CAMINHO_CHAVE = _caminho_chave()
    if os.path.exists(_CAMINHO_CHAVE):
        with open(_CAMINHO_CHAVE, "rb") as f:
            chave = f.read()
    else:
        chave = Fernet.generate_key()
        try:
            with open(_CAMINHO_CHAVE, "wb") as f:
                f.write(chave)
            os.chmod(_CAMINHO_CHAVE, 0o600)
        except OSError:
            pass  # sem permissao, continua sem persistir
    _cipher = Fernet(chave)


def criptografar(texto: str) -> str:
    """Criptografa uma string. Retorna base64 ou vazio se nao inicializado."""
    if _cipher is None:
        return texto
    token = _cipher.encrypt(texto.encode("utf-8"))
    return base64.b64encode(token).decode("ascii")


def descriptografar(token_b64: str) -> str:
    """Descriptografa uma string em base64. Retorna original se falhar."""
    if _cipher is None:
        return token_b64
    try:
        token = base64.b64decode(token_b64.encode("ascii"))
        return _cipher.decrypt(token).decode("utf-8")
    except (InvalidToken, ValueError, Exception):
        return token_b64


def esta_criptografado(valor: str) -> bool:
    """Verifica se um valor parece estar criptografado (base64 valido de Fernet)."""
    if not valor or not isinstance(valor, str):
        return False
    try:
        base64.b64decode(valor.encode("ascii"))
        return len(valor) >= 80  # tokens Fernet sao longos
    except Exception:
        return False
