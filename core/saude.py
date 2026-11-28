"""
Verificacao de saude do hardware (Windows).
Uso direto: python -m core.saude   (de preferencia como administrador)
Tambem e usado pelo server.py na rota /api/saude.
"""
import json
import os
import shutil
import subprocess
import time
from datetime import datetime

import psutil

from core import correcoes

IS_WIN = os.name == "nt"
ORDEM = {"ok": 0, "info": 0, "atencao": 1, "critico": 2}


# ---------- utilitarios ----------
def ps(cmd, timeout=60):
    """Roda um comando PowerShell e devolve o texto. Vazio se falhar."""
    if not IS_WIN:
        return ""
    cmd = "[Console]::OutputEncoding=[Text.Encoding]::UTF8; " + cmd
    try:
        r = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", cmd],
            capture_output=True, text=True, encoding="utf-8", errors="ignore",
            timeout=timeout, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return r.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def ps_json(cmd, timeout=60):
    saida = ps(f"{cmd} | ConvertTo-Json -Compress -Depth 3", timeout)
    if not saida:
        return []
    try:
        dados = json.loads(saida)
    except ValueError:
        return []
    return dados if isinstance(dados, list) else [dados]


def item(nome, valor, status="ok", dica="", metrica=None, correcao=None):
    d = {"nome": nome, "valor": str(valor), "status": status, "dica": dica}
    if correcao:
        d["correcao"] = correcoes.ref(correcao)
    if metrica is not None:
        d["metrica"] = [metrica[0], float(metrica[1])]
    return d


def nivel(valor, atencao, critico):
    if valor >= critico:
        return "critico"
    if valor >= atencao:
        return "atencao"
    return "ok"


def gb(b):
    return f"{b / 1024 ** 3:.0f} GB"


# ---------- discos ----------
CMD_DISCOS = r"""Get-PhysicalDisk | ForEach-Object { $c = $_ | Get-StorageReliabilityCounter -ErrorAction SilentlyContinue; [pscustomobject]@{
 Nome=$_.FriendlyName; Tipo=$_.MediaType.ToString(); Saude=$_.HealthStatus.ToString(); Estado=($_.OperationalStatus -join ','); Tamanho=$_.Size; Temp=$c.Temperature; Desgaste=$c.Wear; ErrosLeitura=$c.ReadErrorsTotal; ErrosEscrita=$c.WriteErrorsTotal; Horas=$c.PowerOnHours } }"""


def checar_discos():
    itens = []
    sem_detalhes = False
    for d in ps_json(CMD_DISCOS):
        tipo = d.get("Tipo") or "?"
        tam = gb(d["Tamanho"]) if d.get("Tamanho") else "?"
        nome = f"{d.get('Nome') or 'Disco'} ({tipo}, {tam})"

        saude = d.get("Saude") or "?"
        st = {"Healthy": "ok", "Warning": "atencao", "Unhealthy": "critico"}.get(saude, "info")
        dica = "Faça backup dos seus dados agora e planeje trocar este disco." if st in ("atencao", "critico") else ""
        itens.append(item(f"{nome}: saúde", f"{saude} ({d.get('Estado') or '?'})", st, dica))

        temp, desgaste = d.get("Temp"), d.get("Desgaste")
        erros_l, erros_e, horas = d.get("ErrosLeitura"), d.get("ErrosEscrita"), d.get("Horas")
        if all(v is None for v in (temp, desgaste, erros_l, erros_e, horas)):
            sem_detalhes = True
            continue

        if temp:
            lim = (50, 60) if tipo == "HDD" else (70, 80)
            st = nivel(temp, *lim)
            itens.append(item(f"{nome}: temperatura", f"{temp} °C", st,
                              "Disco quente. Confira a ventilação do gabinete." if st != "ok" else "",
                              metrica=(f"Disco {d.get('Nome') or '?'}: temperatura (°C)", temp)))
        if desgaste is not None:
            st = nivel(desgaste, 70, 90)
            itens.append(item(f"{nome}: desgaste", f"{desgaste}% da vida útil usada", st,
                              "Disco perto do fim da vida útil. Faça backup e planeje a troca." if st != "ok" else "",
                              metrica=(f"Disco {d.get('Nome') or '?'}: desgaste (%)", desgaste)))
        if erros_l is not None or erros_e is not None:
            total = (erros_l or 0) + (erros_e or 0)
            itens.append(item(f"{nome}: erros de leitura/escrita", total,
                              "atencao" if total > 0 else "ok",
                              "Erros acumulados. Se o número continuar subindo, faça backup e troque o disco." if total else ""))
        if horas:
            itens.append(item(f"{nome}: tempo ligado", f"{horas} h (cerca de {horas // 24} dias)", "info"))

    if sem_detalhes:
        itens.append(item("Detalhes S.M.A.R.T. (temperatura, desgaste, erros)", "indisponível", "info",
                          "Rode o programa como administrador para ler esses dados."))
    if not itens and IS_WIN:
        itens.append(item("Saúde dos discos", "não foi possível ler", "info",
                          "Rode como administrador ou use o CrystalDiskInfo para conferir."))

    for part in psutil.disk_partitions(all=False):
        if "cdrom" in part.opts or not part.fstype:
            continue
        try:
            u = psutil.disk_usage(part.mountpoint)
        except OSError:
            continue
        if u.total < 1024 ** 3:  # ignora volumes minusculos (recuperação, imagens montadas)
            continue
        livre = 100 - u.percent
        st = "critico" if livre < 10 else "atencao" if livre < 20 else "ok"
        dica = "Pouco espaço livre deixa o PC lento e, em SSD, aumenta o desgaste. Libere espaço." if st != "ok" else ""
        sistema = part.mountpoint.upper().startswith(os.environ.get("SystemDrive", "C:").upper())
        itens.append(item(f"Espaço em {part.mountpoint}",
                          f"{livre:.0f}% livre ({gb(u.free)} de {gb(u.total)})", st, dica,
                          correcao="limpar_temporarios" if st != "ok" and sistema else None))
    return itens


# ---------- memoria ----------
def checar_memoria():
    itens = []
    vm, sw = psutil.virtual_memory(), psutil.swap_memory()
    st = nivel(vm.percent, 85, 95)
    itens.append(item("Uso de RAM", f"{vm.percent:.0f}% de {gb(vm.total)}", st,
                      "Pouca RAM livre. Feche programas pesados ou considere mais memória." if st != "ok" else ""))
    if sw.total:
        itens.append(item("Arquivo de paginação", f"{sw.percent:.0f}% de {gb(sw.total)}",
                          nivel(sw.percent, 70, 90)))
    pentes = ps_json("Get-CimInstance Win32_PhysicalMemory | Select-Object Capacity,Speed,ConfiguredClockSpeed")
    if pentes:
        total = sum(p.get("Capacity") or 0 for p in pentes)
        vel = max((p.get("ConfiguredClockSpeed") or p.get("Speed") or 0) for p in pentes)
        itens.append(item("Pentes de memória", f"{len(pentes)} pente(s), {gb(total)}, {vel} MHz", "info",
                          "Para procurar erros na RAM, rode mdsched.exe (Diagnóstico de Memória do Windows)."))
    return itens


# ---------- processador e video ----------
def checar_cpu_gpu():
    itens = []
    cpus = ps_json("Get-CimInstance Win32_Processor | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors")
    if cpus:
        c = cpus[0]
        itens.append(item("Processador",
                          f"{(c.get('Name') or '?').strip()} ({c.get('NumberOfCores')} núcleos, "
                          f"{c.get('NumberOfLogicalProcessors')} threads)", "info"))
    else:
        itens.append(item("Processador", f"{psutil.cpu_count(logical=False)} núcleos, "
                                         f"{psutil.cpu_count()} threads", "info"))

    brutas = ps_json("Get-CimInstance -Namespace root/wmi -ClassName MSAcpi_ThermalZoneTemperature "
                     "-ErrorAction SilentlyContinue | Select-Object CurrentTemperature")
    temps = [t["CurrentTemperature"] / 10 - 273.15 for t in brutas if t.get("CurrentTemperature")]
    temps = [t for t in temps if 0 < t < 120]
    if temps:
        t = max(temps)
        itens.append(item("Temperatura (zona térmica da placa)", f"{t:.0f} °C", nivel(t, 80, 90),
                          "Leitura da placa-mãe, pode diferir da temperatura real dos núcleos.",
                          metrica=("Placa-mãe: temperatura (°C)", t)))
    else:
        itens.append(item("Temperatura da CPU", "indisponível", "info",
                          "O Windows não expõe isso neste PC. Para ver a temperatura real, use o "
                          "LibreHardwareMonitor ou o HWiNFO."))

    nvidia = shutil.which("nvidia-smi")
    achou_gpu = False
    if nvidia:
        try:
            r = subprocess.run(
                [nvidia, "--query-gpu=name,temperature.gpu,utilization.gpu,memory.used,memory.total",
                 "--format=csv,noheader,nounits"],
                capture_output=True, text=True, timeout=15)
            for linha in r.stdout.strip().splitlines():
                nome, temp, uso, mu, mt = [x.strip() for x in linha.split(",")]
                st = nivel(int(temp), 80, 88)
                itens.append(item(f"GPU: {nome}", f"{temp} °C, uso {uso}%, VRAM {mu}/{mt} MiB", st,
                                  "GPU quente. Confira ventoinhas e ventilação." if st != "ok" else "",
                                  metrica=(f"GPU {nome}: temperatura (°C)", int(temp))))
                achou_gpu = True
        except (ValueError, OSError, subprocess.SubprocessError):
            pass
    if not achou_gpu:
        placas = ps_json("Get-CimInstance Win32_VideoController | Select-Object Name")
        nomes = ", ".join(p.get("Name", "?") for p in placas) or "não identificada"
        itens.append(item("Placa de vídeo", nomes, "info",
                          "Temperatura da GPU indisponível sem o nvidia-smi."))
    return itens


# ---------- sensores reais (LibreHardwareMonitor / OpenHardwareMonitor) ----------
def checar_sensores():
    if not IS_WIN:
        return [item("Sensores", "indisponíveis fora do Windows", "info")]
    sensores = []
    for ns in ("root/LibreHardwareMonitor", "root/OpenHardwareMonitor"):
        sensores = ps_json(
            "Get-CimInstance -Namespace " + ns + " -ClassName Sensor -ErrorAction SilentlyContinue | "
            "Where-Object { $_.SensorType -in 'Temperature','Fan' } | "
            "Select-Object Name,SensorType,Value,Identifier")
        if sensores:
            break
    if not sensores:
        return [item("LibreHardwareMonitor", "não encontrado", "info",
                     "Abra o LibreHardwareMonitor e deixe aberto. Assim o painel lê as temperaturas "
                     "e ventoinhas reais da CPU, GPU e discos.")]
    itens = []
    ordenados = sorted(sensores, key=lambda x: (x.get("SensorType") or "", x.get("Identifier") or ""))
    for s in ordenados:
        v, nome = s.get("Value"), s.get("Name") or "?"
        ident = (s.get("Identifier") or "").lower()
        if v is None:
            continue
        if s.get("SensorType") == "Temperature":
            lim = (85, 95) if "cpu" in ident else (80, 88) if "gpu" in ident else (70, 85)
            st = nivel(v, *lim)
            itens.append(item(f"{nome} ({ident})", f"{v:.0f} °C", st,
                              "Temperatura alta. Confira ventoinhas, poeira e ventilação." if st != "ok" else "",
                              metrica=(f"Sensor {ident}: {nome} (°C)", v)))
        else:
            itens.append(item(f"{nome} ({ident})", f"{v:.0f} RPM", "info"))
    return itens


# ---------- erros do sistema ----------
CMD_EVENTOS = r"""Get-WinEvent -FilterHashtable @{LogName='System';Level=1,2;StartTime=(Get-Date).AddDays(-7)} -ErrorAction SilentlyContinue | Where-Object { $_.ProviderName -match 'disk|Ntfs|volmgr|Kernel-Power|WHEA|stornvme|storahci|nvlddmkm|atikmpag|amdkmdag' } | Group-Object ProviderName | ForEach-Object { [pscustomobject]@{ Nome=$_.Name; Qtd=$_.Count } }"""


def checar_eventos():
    if not IS_WIN:
        return [item("Log de eventos", "indisponível fora do Windows", "info")]
    eventos = ps_json(CMD_EVENTOS, timeout=90)
    if not eventos:
        return [item("Erros críticos de hardware, disco e energia", "nenhum nos últimos 7 dias", "ok")]
    itens = []
    for e in eventos:
        nome, qtd = e.get("Nome") or "?", e.get("Qtd") or 0
        baixo = nome.lower()
        if "whea" in baixo:
            st = "critico"
            dica = ("O processador ou a placa-mãe reportou erro de hardware. Pode ser overclock, "
                    "temperatura alta ou peça com defeito.")
        elif "kernel-power" in baixo:
            st = "atencao"
            dica = "O PC desligou sem avisar. Pode ser fonte, queda de energia ou superaquecimento."
        elif any(k in baixo for k in ("nvlddmkm", "atikmpag", "amdkmdag")):
            st = "atencao"
            dica = "O driver de vídeo travou ou reiniciou. Atualize o driver e confira a temperatura da GPU."
        else:
            st = "critico" if qtd >= 5 else "atencao"
            dica = "Erros ligados ao disco. Faça backup e confira o estado do disco acima."
        itens.append(item(f"{nome}", f"{qtd} ocorrência(s) em 7 dias", st, dica))
    return itens


# ---------- sistema ----------
def checar_sistema():
    itens = []
    if not IS_WIN:
        itens.append(item("Sistema", "esta verificação foi feita para Windows", "info",
                          "Vários itens ficam indisponíveis em outros sistemas."))
    dias = (time.time() - psutil.boot_time()) / 86400
    itens.append(item("Tempo ligado desde a última inicialização", f"{dias:.1f} dias",
                      "atencao" if dias >= 30 else "ok",
                      "Reiniciar de vez em quando libera memória e aplica atualizações." if dias >= 30 else "",
                      correcao="reiniciar" if dias >= 30 else None))
    try:
        bat = psutil.sensors_battery()
    except (AttributeError, OSError):
        bat = None
    if bat:
        st = "atencao" if bat.percent < 20 and not bat.power_plugged else "ok"
        itens.append(item("Bateria", f"{bat.percent:.0f}% ({'carregando' if bat.power_plugged else 'na bateria'})", st))
    return itens


# ---------- tudo junto ----------
def verificar_saude():
    etapas = [
        ("Discos", checar_discos),
        ("Memória", checar_memoria),
        ("Processador e vídeo", checar_cpu_gpu),
        ("Sensores reais", checar_sensores),
        ("Erros do sistema (7 dias)", checar_eventos),
        ("Sistema", checar_sistema),
    ]
    secoes = []
    for titulo, fn in etapas:
        try:
            itens = fn()
        except Exception as e:  # uma checagem com problema nao derruba as outras
            itens = [item("Falha nesta verificação", str(e), "info")]
        secoes.append({"titulo": titulo, "itens": itens})
    pior = max((i["status"] for s in secoes for i in s["itens"]),
               key=lambda s: ORDEM[s], default="ok")
    if pior == "info":
        pior = "ok"
    return {"hora": datetime.now().strftime("%d/%m/%Y %H:%M:%S"), "status": pior, "secoes": secoes}


if __name__ == "__main__":
    print("Verificando o hardware, pode levar alguns segundos...\n")
    r = verificar_saude()
    rotulo = {"ok": "OK     ", "info": "INFO   ", "atencao": "ATENCAO", "critico": "CRITICO"}
    for s in r["secoes"]:
        print(f"== {s['titulo']} ==")
        for i in s["itens"]:
            print(f"[{rotulo[i['status']]}] {i['nome']}: {i['valor']}")
            if i["dica"]:
                print(f"           -> {i['dica']}")
        print()
    print(f"Resultado geral: {r['status'].upper()}")
