"""
Autenticacao e protecao CSRF para a API local (baseado no padrao AmTechBot).
- Token de sessao gerado na primeira executacao, armazenado criptografado.
- CSRF: token obrigatorio no body e no header X-CSRFToken para requisicoes mutantes.
"""
import os
import secrets
import threading
import time

from core import cripto
from core import caminhos

CAMINHO_TOKEN = os.path.join(caminhos.dados(), "session.key")
_trava = threading.Lock()

_TOKEN_SESSAO = None
_CSRF_TOKENS = {}  # token -> timestamp de criacao
_TTL_CSRF = 30 * 60  # 30 minutos


def _gerar_token():
    return secrets.token_urlsafe(32)


def iniciar():
    """Carrega ou gera o token de sessao."""
    global _TOKEN_SESSAO
    with _trava:
        if os.path.exists(CAMINHO_TOKEN):
            try:
                with open(CAMINHO_TOKEN, "r", encoding="utf-8") as f:
                    valor = f.read().strip()
                _TOKEN_SESSAO = cripto.descriptografar(valor)
            except (OSError, ValueError):
                _TOKEN_SESSAO = _gerar_token()
                _salvar()
        else:
            _TOKEN_SESSAO = _gerar_token()
            _salvar()


def _salvar():
    try:
        with open(CAMINHO_TOKEN, "w", encoding="utf-8") as f:
            f.write(cripto.criptografar(_TOKEN_SESSAO))
        os.chmod(CAMINHO_TOKEN, 0o600)
    except OSError:
        pass


def token_sessao():
    return _TOKEN_SESSAO


def verificar_token(token_fornecido):
    """Verifica se o token de sessao esta correto."""
    if not _TOKEN_SESSAO:
        return False
    return secrets.compare_digest(str(token_fornecido or ""), _TOKEN_SESSAO)


def gerar_csrf():
    """Gera um novo token CSRF."""
    tok = secrets.token_urlsafe(24)
    with _trava:
        _CSRF_TOKENS[tok] = time.time()
    return tok


def validar_csrf(token_body, token_header):
    """Valida CSRF: token no body e no header devem coincidir e nao estar expirados."""
    agora = time.time()
    with _trava:
        # limpa expirados
        expirados = [t for t, ts in _CSRF_TOKENS.items() if agora - ts > _TTL_CSRF]
        for t in expirados:
            del _CSRF_TOKENS[t]

        if not token_body or not token_header:
            return False
        if token_body != token_header:
            return False
        if token_body not in _CSRF_TOKENS:
            return False
        return True


def invalida_csrf(token):
    with _trava:
        _CSRF_TOKENS.pop(token, None)
