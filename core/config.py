"""Configuracoes do painel (salvas em config.json ao lado do programa).
Chaves sensiveis (ex: virustotal_key) sao armazenadas criptografadas com Fernet."""
import copy
import json
import os
import threading

from core import caminhos
from core import cripto

CAMINHO = os.path.join(caminhos.dados(), "config.json")
_trava = threading.Lock()

PADRAO = {
    "ignorar": [
        "\\programdata\\microsoft\\windows defender\\",
        "\\program files\\windows defender\\",
        "\\windows\\system32\\", "\\windows\\syswow64\\",
        "\\appdata\\roaming\\uv\\python\\",
        "\\temp\\vscode-stable", "\\temp\\is-",
    ],
    "ignorar_assinados": True,
    "limite_cpu": 60,
    "virustotal_key": "",
    "virustotal_key_enc": "",   # versao criptografada da chave
    "idade_min_horas": 24,      # idade mínima para limpeza (horas)
    "auto": {"ativo": False, "intervalo_min": 15, "notificar": True},
}


def _descriptografar_chave(cfg):
    """Devolve a chave VirusTotal descriptografada, se houver.

    So a versao criptografada (virustotal_key_enc) e usada. Nao ha
    fallback para texto puro: se nao houver versao cifrada, retorna vazio.
    """
    enc = cfg.get("virustotal_key_enc", "") or ""
    if enc:
        return cripto.descriptografar(enc)
    return ""


def carregar():
    cfg = copy.deepcopy(PADRAO)
    try:
        with open(CAMINHO, encoding="utf-8") as f:
            salvo = json.load(f)
        for k, v in salvo.items():
            if k == "auto" and isinstance(v, dict):
                cfg["auto"].update(v)
            else:
                cfg[k] = v
    except (OSError, ValueError):
        pass
    # garante compatibilidade: se so tem chave pura, criptografa e substitui
    if cfg.get("virustotal_key") and not cfg.get("virustotal_key_enc"):
        cfg["virustotal_key_enc"] = cripto.criptografar(cfg["virustotal_key"])
        cfg["virustotal_key"] = ""
    return cfg


def salvar(cfg):
    with _trava:
        tmp = CAMINHO + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
        os.replace(tmp, CAMINHO)
        try:
            os.chmod(CAMINHO, 0o600)
        except OSError:
            pass


def publica(cfg):
    """Versao segura para mandar ao navegador (sem a chave do VirusTotal)."""
    p = copy.deepcopy(cfg)
    chave = _descriptografar_chave(p)
    p["virustotal_configurada"] = bool(chave)
    p.pop("virustotal_key", None)
    p.pop("virustotal_key_enc", None)
    return p


def norm_caminho(txt):
    return str(txt).strip().lower().replace("/", "\\")


def atualizar(parcial):
    """Aplica so campos conhecidos e validados."""
    cfg = carregar()
    if isinstance(parcial.get("ignorar"), list):
        vistos = []
        for x in parcial["ignorar"][:300]:
            n = norm_caminho(x)
            if n and n not in vistos:
                vistos.append(n)
        cfg["ignorar"] = vistos
    if isinstance(parcial.get("ignorar_assinados"), bool):
        cfg["ignorar_assinados"] = parcial["ignorar_assinados"]
    if isinstance(parcial.get("limite_cpu"), (int, float)):
        cfg["limite_cpu"] = max(10, min(400, int(parcial["limite_cpu"])))
    if isinstance(parcial.get("virustotal_key"), str):
        chave = parcial["virustotal_key"].strip()[:128]
        cfg["virustotal_key_enc"] = cripto.criptografar(chave) if chave else ""
        cfg["virustotal_key"] = ""
    if isinstance(parcial.get("idade_min_horas"), (int, float)):
        cfg["idade_min_horas"] = max(1, min(720, int(parcial["idade_min_horas"])))
    a = parcial.get("auto")
    if isinstance(a, dict):
        if isinstance(a.get("ativo"), bool):
            cfg["auto"]["ativo"] = a["ativo"]
        if isinstance(a.get("notificar"), bool):
            cfg["auto"]["notificar"] = a["notificar"]
        if isinstance(a.get("intervalo_min"), (int, float)):
            cfg["auto"]["intervalo_min"] = max(1, min(1440, int(a["intervalo_min"])))
    salvar(cfg)
    return cfg
