"""Verificacoes de seguranca do Windows (Defender, firewall, UAC, etc)."""
from datetime import datetime

from core import correcoes
from core import saude
from core.saude import item, ps, ps_json

NUNCA = 4294967295


def _dias(n):
    return "nunca" if n is None or n >= NUNCA else f"{n} dia(s) atrás"


def checar_antivirus():
    itens = []
    d = ps_json("Get-MpComputerStatus | Select-Object AntivirusEnabled,RealTimeProtectionEnabled,"
                "AntivirusSignatureAge,QuickScanAge,IsTamperProtected")
    outros = ps_json("Get-CimInstance -Namespace root/SecurityCenter2 -ClassName AntiVirusProduct "
                     "-ErrorAction SilentlyContinue | Select-Object displayName")
    if outros:
        itens.append(item("Antivírus registrados no Windows",
                          ", ".join(o.get("displayName", "?") for o in outros), "info"))
    if not d:
        itens.append(item("Windows Defender", "não foi possível ler", "info",
                          "Pode haver outro antivírus gerenciando a proteção, ou falta permissão de administrador."))
        return itens
    d = d[0]
    ativo = bool(d.get("AntivirusEnabled"))
    itens.append(item("Antivírus (Defender)", "ativo" if ativo else "desligado",
                      "ok" if ativo else "critico",
                      "" if ativo else "Ligue em Segurança do Windows > Proteção contra vírus e ameaças."))
    rt = bool(d.get("RealTimeProtectionEnabled"))
    itens.append(item("Proteção em tempo real", "ligada" if rt else "desligada",
                      "ok" if rt else "critico",
                      "" if rt else "Sem isso, arquivos perigosos não são barrados na hora.",
                      correcao=None if rt else "defender_tempo_real"))
    idade = d.get("AntivirusSignatureAge")
    if idade is not None:
        st = "ok" if idade <= 2 else "atencao" if idade <= 7 else "critico"
        itens.append(item("Definições de vírus", _dias(idade), st,
                          "Atualize em Segurança do Windows > Proteção contra vírus e ameaças." if st != "ok" else "",
                          correcao="defender_definicoes" if st != "ok" else None))
    rapida = d.get("QuickScanAge")
    if rapida is not None:
        st = "atencao" if rapida >= NUNCA or rapida > 7 else "ok"
        itens.append(item("Última verificação rápida", _dias(rapida), st,
                          "Faça uma verificação completa de vez em quando." if st != "ok" else "",
                          correcao="defender_verificacao" if st != "ok" else None))
    if d.get("IsTamperProtected") is False:
        itens.append(item("Proteção contra adulteração", "desligada", "atencao",
                          "Impede que programas mal-intencionados desliguem o Defender."))
    return itens


def checar_firewall():
    perfis = ps_json("Get-NetFirewallProfile | ForEach-Object { [pscustomobject]@{ Nome=$_.Name; "
                     "Ativo=$_.Enabled.ToString() } }")
    if not perfis:
        return [item("Firewall", "não foi possível ler", "info", "Rode como administrador.")]
    itens = []
    for p in perfis:
        on = p.get("Ativo") == "True"
        itens.append(item(f"Firewall: perfil {p.get('Nome')}", "ligado" if on else "desligado",
                          "ok" if on else "atencao",
                          "" if on else "Ligue o firewall em Segurança do Windows > Firewall e proteção de rede.",
                          correcao=f"firewall:{p.get('Nome')}" if not on and p.get("Nome") in correcoes.PERFIS else None))
    return itens


def checar_sistema_win():
    itens = []
    uac = ps(r"(Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System' "
             r"-ErrorAction SilentlyContinue).EnableLUA")
    if uac:
        itens.append(item("Controle de Conta de Usuário (UAC)", "ligado" if uac == "1" else "desligado",
                          "ok" if uac == "1" else "atencao",
                          "" if uac == "1" else "Sem o UAC, programas rodam com poderes de administrador sem avisar.",
                          correcao=None if uac == "1" else "uac_ligar"))
    pend = ps(r"$a=Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Component Based Servicing\RebootPending'; "
              r"$b=Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired'; "
              r"$a -or $b")
    if pend:
        itens.append(item("Reinício pendente", "sim" if pend == "True" else "não",
                          "atencao" if pend == "True" else "ok",
                          "Reinicie o PC para terminar de aplicar atualizações." if pend == "True" else "",
                          correcao="reiniciar" if pend == "True" else None))
    rdp = ps(r"(Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\Terminal Server' "
             r"-ErrorAction SilentlyContinue).fDenyTSConnections")
    if rdp:
        aberto = rdp == "0"
        itens.append(item("Área de trabalho remota (RDP)", "ligada" if aberto else "desligada",
                          "atencao" if aberto else "ok",
                          "Se você não usa acesso remoto, desligue. É um alvo comum de ataque." if aberto else "",
                          correcao="rdp_desligar" if aberto else None))
    smb1 = ps("(Get-SmbServerConfiguration -ErrorAction SilentlyContinue).EnableSMB1Protocol")
    if smb1:
        itens.append(item("SMBv1 (protocolo antigo)", "ligado" if smb1 == "True" else "desligado",
                          "critico" if smb1 == "True" else "ok",
                          "Protocolo antigo e vulnerável. Desative nos Recursos do Windows." if smb1 == "True" else "",
                          correcao="smb1_desligar" if smb1 == "True" else None))
    sb = ps("Confirm-SecureBootUEFI -ErrorAction SilentlyContinue")
    if sb:
        itens.append(item("Secure Boot", "ligado" if sb == "True" else "desligado",
                          "ok" if sb == "True" else "info"))
    admins = ps_json("Get-LocalGroupMember -SID S-1-5-32-544 -ErrorAction SilentlyContinue | Select-Object Name")
    if admins:
        nomes = ", ".join(a.get("Name", "?") for a in admins)
        itens.append(item("Contas administradoras", f"{len(admins)}: {nomes}",
                          "atencao" if len(admins) > 2 else "ok",
                          "Quanto menos contas com poder de administrador, melhor." if len(admins) > 2 else ""))
    return itens


def verificar_seguranca():
    if not saude.IS_WIN:
        secoes = [{"titulo": "Segurança do Windows", "itens": [
            item("Segurança", "esta verificação foi feita para Windows", "info")]}]
    else:
        secoes = []
        for titulo, fn in (("Antivírus", checar_antivirus), ("Firewall", checar_firewall),
                           ("Configurações do Windows", checar_sistema_win)):
            try:
                itens = fn()
            except Exception as e:
                itens = [item("Falha nesta verificação", str(e), "info")]
            secoes.append({"titulo": titulo, "itens": itens})
    pior = max((i["status"] for s in secoes for i in s["itens"]),
               key=lambda s: saude.ORDEM[s], default="ok")
    return {"hora": datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
            "status": "ok" if pior == "info" else pior, "secoes": secoes}
