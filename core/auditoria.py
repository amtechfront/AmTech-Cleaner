"""
Auditoria de seguranca: registra quem executou o que, quando.
Salva em arquivo de log separado e na tabela acoes do SQLite.
"""
import os
import threading
import time

from core import caminhos
from core import db

CAMINHO_LOG = os.path.join(caminhos.dados(), "auditoria.log")
_trava = threading.Lock()


def registrar(acao, detalhe, usuario="local", ip="127.0.0.1"):
    """Registra um evento de seguranca no log e no banco."""
    ts = time.strftime("%d/%m/%Y %H:%M:%S", time.localtime())
    linha = f"[{ts}] {usuario}@{ip} {acao}: {detalhe}\n"
    with _trava:
        try:
            with open(CAMINHO_LOG, "a", encoding="utf-8") as f:
                f.write(linha)
        except OSError:
            pass
    try:
        db.acao("auditoria_" + acao, f"{usuario}@{ip}: {detalhe[:500]}")
    except Exception:
        pass
