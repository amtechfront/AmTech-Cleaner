"""Correcoes automaticas para os problemas encontrados.
So executa itens desta lista fixa. O navegador manda apenas o identificador."""
import os
import subprocess

from core import limpeza

IS_WIN = os.name == "nt"
PERFIS = {"Domain", "Private", "Public"}
CRIAR = getattr(subprocess, "CREATE_NO_WINDOW", 0)
UAC = r"HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System"
TS = r"HKLM:\SYSTEM\CurrentControlSet\Control\Terminal Server"


def _ps(cmd, timeout=60):
    """(ok, saida). Qualquer erro do PowerShell vira ok=False com a mensagem."""
    try:
        r = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command",
             "$ErrorActionPreference='Stop'; " + cmd],
            capture_output=True, text=True, encoding="utf-8", errors="ignore",
            timeout=timeout, creationflags=CRIAR)
    except (OSError, subprocess.SubprocessError) as e:
        return False, str(e)
    if r.returncode == 0:
        return True, (r.stdout or "").strip()
    erro = (r.stderr or "").strip().splitlines()
    return False, erro[0] if erro else "falhou"


def _limpar_temp():
    r = limpeza.executar()
    return f"Liberados {r['liberado'] / 1048576:.0f} MB ({r['apagados']} arquivos apagados)."


def _iniciar_verificacao():
    subprocess.Popen(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                      "Start-MpScan -ScanType QuickScan"], creationflags=CRIAR)
    return "Verificacao rapida iniciada em segundo plano. Pode levar alguns minutos."


def _def_ok(saida):
    try:
        return int(saida) <= 2
    except ValueError:
        return False


CATALOGO = {
    "defender_tempo_real": {
        "rotulo": "Ligar protecao", "lote": True,
        "confirmar": "Ligar a protecao em tempo real do Windows Defender?",
        "aplicar": "Set-MpPreference -DisableRealtimeMonitoring $false",
        "verificar": "(Get-MpComputerStatus).RealTimeProtectionEnabled",
        "esperado": lambda s: s.strip() == "True",
        "falha": "O Windows nao confirmou. A Protecao contra Adulteracao ou outro antivirus pode estar "
                 "controlando isso. Ligue em Seguranca do Windows > Protecao contra virus.",
        "msg_ok": "Protecao em tempo real ligada.",
    },
    "defender_definicoes": {
        "rotulo": "Atualizar definicoes", "lote": True, "timeout": 240,
        "confirmar": "Baixar as definicoes de virus mais recentes? Precisa de internet.",
        "aplicar": "Update-MpSignature",
        "verificar": "(Get-MpComputerStatus).AntivirusSignatureAge", "esperado": _def_ok,
        "falha": "As definicoes nao atualizaram. Confira a conexao com a internet.",
        "msg_ok": "Definicoes de virus atualizadas.",
    },
    "defender_verificacao": {
        "rotulo": "Verificar agora", "lote": True, "python": _iniciar_verificacao,
        "confirmar": "Iniciar uma verificacao rapida do Defender em segundo plano?",
    },
    "firewall": {
        "rotulo": "Ligar firewall", "lote": True, "arg": PERFIS,
        "confirmar": "Ligar o Firewall do Windows no perfil {arg}?",
        "aplicar": "Set-NetFirewallProfile -Profile {arg} -Enabled True",
        "verificar": "(Get-NetFirewallProfile -Name {arg}).Enabled.ToString()",
        "esperado": lambda s: s.strip() == "True",
        "msg_ok": "Firewall ligado.",
    },
    "limpar_temporarios": {
        "rotulo": "Limpar temporarios", "lote": True, "admin": False, "python": _limpar_temp,
        "confirmar": "Apagar arquivos temporarios com mais de 1 dia? Arquivos em uso sao ignorados.",
    },
    "uac_ligar": {
        "rotulo": "Ligar UAC",
        "confirmar": "Ligar o Controle de Conta de Usuario (UAC)? Sera preciso reiniciar o PC depois.",
        "aplicar": f"Set-ItemProperty '{UAC}' -Name EnableLUA -Value 1 -Type DWord",
        "verificar": f"(Get-ItemProperty '{UAC}').EnableLUA", "esperado": lambda s: s.strip() == "1",
        "msg_ok": "UAC ligado. Reinicie o PC para valer.",
    },
    "rdp_desligar": {
        "rotulo": "Desligar acesso remoto",
        "confirmar": "Desligar a Area de Trabalho Remota? Se voce usa acesso remoto a este PC, va perder esse "
                     "acesso (dá para desfazer em seguida).",
        "aplicar": f"Set-ItemProperty '{TS}' -Name fDenyTSConnections -Value 1 -Type DWord",
        "verificar": f"(Get-ItemProperty '{TS}').fDenyTSConnections", "esperado": lambda s: s.strip() == "1",
        "desfazer": f"Set-ItemProperty '{TS}' -Name fDenyTSConnections -Value 0 -Type DWord",
        "msg_ok": "Acesso remoto desligado.",
    },
    "smb1_desligar": {
        "rotulo": "Desativar SMBv1",
        "confirmar": "Desativar o protocolo SMBv1? Alguns aparelhos muito antigos (NAS, impressoras) podem parar de "
                     "aparecer na rede. Dá para desfazer em seguida.",
        "aplicar": "Set-SmbServerConfiguration -EnableSMB1Protocol $false -Force -Confirm:$false",
        "verificar": "(Get-SmbServerConfiguration).EnableSMB1Protocol", "esperado": lambda s: s.strip() == "False",
        "desfazer": "Set-SmbServerConfiguration -EnableSMB1Protocol $true -Force -Confirm:$false",
        "msg_ok": "SMBv1 desativado.",
    },
    "reiniciar": {
        "rotulo": "Reiniciar o PC",
        "confirmar": "Reiniciar o PC em 60 segundos? Salve seu trabalho antes. Dá para cancelar logo depois.",
        "aplicar": 'shutdown.exe /r /t 60 /c "AmTech Cleaner: reinicio solicitado"',
        "desfazer": "shutdown.exe /a",
        "msg_ok": "O PC reinicia em 60 segundos. Clique em Desfazer para cancelar.",
    },
}


def _resolver(cid):
    base, _, arg = str(cid).partition(":")
    c = CATALOGO.get(base)
    if not c:
        raise ValueError("Correcao desconhecida.")
    if c.get("arg"):
        if arg not in c["arg"]:
            raise ValueError("Parametro invalido.")
    elif arg:
        raise ValueError("Parametro invalido.")
    return c, arg


def _fmt(txt, arg):
    return txt.format(arg=arg) if arg else txt


def ref(cid):
    """Descricao da correcao para mandar ao navegador junto do item."""
    c, arg = _resolver(cid)
    return {"id": cid, "rotulo": c["rotulo"], "confirmar": _fmt(c["confirmar"], arg),
            "lote": bool(c.get("lote")), "desfazer": bool(c.get("desfazer"))}


def precisa_admin(cid):
    c, _ = _resolver(cid)
    return c.get("admin", True)


def aplicar(cid):
    c, arg = _resolver(cid)
    if c.get("python"):
        return c["python"]()
    if not IS_WIN:
        raise ValueError("Disponível só no Windows.")
    ok, saida = _ps(_fmt(c["aplicar"], arg), c.get("timeout", 60))
    if not ok:
        raise ValueError(f"O Windows recusou: {saida}")
    if c.get("verificar"):
        ok2, s2 = _ps(_fmt(c["verificar"], arg))
        if not ok2 or not c["esperado"](s2):
            raise ValueError(c.get("falha", "O Windows nao confirmou a mudança."))
    return c.get("msg_ok", "Correcao aplicada.")


def desfazer(cid):
    c, arg = _resolver(cid)
    if not c.get("desfazer"):
        raise ValueError("Esta correcao nao pode ser desfeita.")
    if not IS_WIN:
        raise ValueError("Disponível só no Windows.")
    ok, saida = _ps(_fmt(c["desfazer"], arg))
    if not ok:
        raise ValueError(f"O Windows recusou: {saida}")
    return "Desfeito."
