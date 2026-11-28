"""Historico em SQLite: amostras, metricas de saude, varreduras, alertas e acoes."""
import os
import sqlite3
import threading
import time

from core import caminhos

CAMINHO = os.path.join(caminhos.dados(), "historico.db")
_trava = threading.Lock()

ESQUEMA = """
CREATE TABLE IF NOT EXISTS amostras (ts INTEGER, cpu REAL, ram REAL, up REAL, down REAL);
CREATE INDEX IF NOT EXISTS i_amostras ON amostras(ts);
CREATE TABLE IF NOT EXISTS metricas (ts INTEGER, chave TEXT, valor REAL);
CREATE INDEX IF NOT EXISTS i_metricas ON metricas(chave, ts);
CREATE TABLE IF NOT EXISTS varreduras (ts INTEGER, altos INTEGER, medios INTEGER, baixos INTEGER);
CREATE TABLE IF NOT EXISTS alertas (id INTEGER PRIMARY KEY AUTOINCREMENT, ts INTEGER,
    nivel TEXT, texto TEXT, lido INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS acoes (ts INTEGER, tipo TEXT, detalhe TEXT);
"""


def _agora():
    return int(time.time())


def _rodar(sql, args=(), leitura=False, muitos=False):
    with _trava:
        con = sqlite3.connect(CAMINHO, timeout=10)
        con.row_factory = sqlite3.Row
        try:
            # WAL mode para melhor concorrencia leitura/escrita
            con.execute("PRAGMA journal_mode=WAL")
            con.execute("PRAGMA synchronous=NORMAL")
            if muitos:
                con.executemany(sql, args)
                con.commit()
                return None
            cur = con.execute(sql, args)
            if leitura:
                return [dict(r) for r in cur.fetchall()]
            con.commit()
            return cur.lastrowid
        finally:
            con.close()


def iniciar():
    with _trava:
        con = sqlite3.connect(CAMINHO, timeout=10)
        try:
            con.executescript(ESQUEMA)
            con.commit()
        finally:
            con.close()


def amostra(cpu, ram, up, down):
    _rodar("INSERT INTO amostras VALUES (?,?,?,?,?)", (_agora(), cpu, ram, up, down))


def metricas(lista):
    ts = _agora()
    if lista:
        _rodar("INSERT INTO metricas VALUES (?,?,?)", [(ts, c, v) for c, v in lista], muitos=True)


def varredura(altos, medios, baixos):
    _rodar("INSERT INTO varreduras VALUES (?,?,?,?)", (_agora(), altos, medios, baixos))


def alerta(nivel, texto):
    return _rodar("INSERT INTO alertas (ts, nivel, texto) VALUES (?,?,?)", (_agora(), nivel, texto))


def acao(tipo, detalhe):
    _rodar("INSERT INTO acoes VALUES (?,?,?)", (_agora(), tipo, detalhe[:500]))


def listar_alertas(limite=40):
    return _rodar("SELECT id, ts, nivel, texto, lido FROM alertas ORDER BY id DESC LIMIT ?",
                  (limite,), True)


def marcar_lidos():
    _rodar("UPDATE alertas SET lido=1 WHERE lido=0")


def serie_amostras(horas=24, max_pontos=240):
    rows = _rodar("SELECT ts, cpu, ram, up, down FROM amostras WHERE ts>=? ORDER BY ts",
                  (_agora() - int(horas * 3600),), True)
    if len(rows) > max_pontos:
        passo = len(rows) / max_pontos
        rows = [rows[int(i * passo)] for i in range(max_pontos)]
    return rows


def chaves_metricas():
    return _rodar("SELECT chave, COUNT(*) AS n, MAX(ts) AS ultimo FROM metricas "
                  "GROUP BY chave ORDER BY chave", (), True)


def serie_metrica(chave, dias=30, max_pontos=240):
    rows = _rodar("SELECT ts, valor FROM metricas WHERE chave=? AND ts>=? ORDER BY ts",
                  (chave, _agora() - dias * 86400), True)
    if len(rows) > max_pontos:
        passo = len(rows) / max_pontos
        rows = [rows[int(i * passo)] for i in range(max_pontos)]
    return rows


def serie_varreduras(dias=30):
    return _rodar("SELECT ts, altos, medios, baixos FROM varreduras WHERE ts>=? ORDER BY ts DESC LIMIT 50",
                  (_agora() - dias * 86400,), True)


def limpar_antigos():
    agora = _agora()
    _rodar("DELETE FROM amostras WHERE ts<?", (agora - 30 * 86400,))
    _rodar("DELETE FROM metricas WHERE ts<?", (agora - 365 * 86400,))
    _rodar("DELETE FROM alertas WHERE ts<?", (agora - 90 * 86400,))
    _rodar("DELETE FROM varreduras WHERE ts<?", (agora - 180 * 86400,))
