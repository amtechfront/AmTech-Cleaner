"""Quarentena: tira um arquivo suspeito de circulacao sem apagar (da para restaurar)."""
import json
import os
import shutil
import time

import psutil

from core import caminhos
from core import varredura


def _pasta():
    p = os.path.join(caminhos.dados(), "quarentena")
    os.makedirs(p, exist_ok=True)
    return p


# Diretorios do sistema que nunca podem ser alvo de restauracao
_DIRETORIOS_PROIBIDOS = (
    os.path.normcase(os.environ.get("SystemRoot", r"C:\Windows")) + os.sep,
    os.path.normcase(os.path.join(os.environ.get("SystemDrive", "C:"), "Program Files")) + os.sep,
    os.path.normcase(os.path.join(os.environ.get("SystemDrive", "C:"), "Program Files (x86)")) + os.sep,
    os.path.normcase(os.path.join(os.environ.get("SystemDrive", "C:"), "Windows")) + os.sep,
)


def _caminho_seguro(caminho):
    """Valida que o caminho esta dentro de diretorios permitidos para restauracao."""
    if not caminho:
        return False
    norm = os.path.normcase(os.path.abspath(caminho))
    for proibido in _DIRETORIOS_PROIBIDOS:
        if norm.startswith(proibido):
            return False
    return True


def _ler():
    try:
        with open(os.path.join(_pasta(), "indice.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


def _gravar(lista):
    caminho = os.path.join(_pasta(), "indice.json")
    with open(caminho + ".tmp", "w", encoding="utf-8") as f:
        json.dump(lista, f, ensure_ascii=False, indent=1)
    os.replace(caminho + ".tmp", caminho)


def listar():
    return [{**i, "existe": os.path.isfile(i["destino"])} for i in _ler()]


def isolar(f):
    exe = f.get("exe")
    if not exe or not os.path.isfile(exe):
        raise ValueError("Arquivo não encontrado.")
    win = (os.environ.get("SystemRoot") or "C:\\Windows").lower()
    if os.path.abspath(exe).lower().startswith(win + os.sep):
        raise ValueError("Arquivos do Windows não podem ir para a quarentena.")

    extra = ""
    if f.get("pid"):
        try:
            varredura.encerrar(f)
        except psutil.NoSuchProcess:
            pass
    if f.get("tipo") == "inicio":
        try:
            varredura.desativar_inicio(f)
            extra = " Também foi removido da inicialização."
        except (OSError, ValueError, KeyError):
            extra = " Não foi possível remover da inicialização."

    ident = str(int(time.time() * 1000))
    destino = os.path.join(_pasta(), f"{ident}_{os.path.basename(exe)}.quarentena")
    try:
        shutil.move(exe, destino)
    except PermissionError:
        raise ValueError("O arquivo está em uso ou protegido. Feche o programa e tente de novo.")
    lista = _ler()
    lista.append({"id": ident, "nome": os.path.basename(exe), "original": exe, "destino": destino,
                  "ts": int(time.time())})
    _gravar(lista)
    return "Arquivo movido para a quarentena." + extra


def _achar(ident):
    for i in _ler():
        if i["id"] == str(ident):
            return i
    raise ValueError("Item não encontrado na quarentena.")


def restaurar(ident):
    i = _achar(ident)
    if os.path.exists(i["original"]):
        raise ValueError("Já existe um arquivo no local original.")
    if not os.path.isfile(i["destino"]):
        raise ValueError("O arquivo da quarentena não existe mais.")
    if not _caminho_seguro(i["original"]):
        raise ValueError("Caminho original não permitido para restauração.")
    os.makedirs(os.path.dirname(i["original"]), exist_ok=True)
    shutil.move(i["destino"], i["original"])
    _gravar([x for x in _ler() if x["id"] != i["id"]])
    return "Arquivo restaurado ao local original."


def excluir(ident):
    i = _achar(ident)
    try:
        os.remove(i["destino"])
    except FileNotFoundError:
        pass
    _gravar([x for x in _ler() if x["id"] != i["id"]])
    return "Arquivo excluído definitivamente."
