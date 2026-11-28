"""Onde ficam os arquivos do programa, tanto rodando por script quanto como .exe."""
import os
import sys


def empacotado():
    return bool(getattr(sys, "frozen", False))


def recursos():
    """Pasta com os arquivos embutidos (interface compilada)."""
    if getattr(sys, "frozen", False):
        return getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    # Em desenvolvimento, retornar a raiz do projeto (pai da pasta core/)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def dados():
    """Pasta gravavel e permanente para config, historico e log."""
    if empacotado():
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
        pasta = os.path.join(base, "AmTechCleaner")
    else:
        pasta = os.path.dirname(os.path.abspath(__file__))
    os.makedirs(pasta, exist_ok=True)
    return pasta
