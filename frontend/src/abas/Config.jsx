import { useEffect, useState } from "react";
import { api, post, testarVirusTotal, testarNotificacao, exportarConfig, importarConfig, statusSistema, renovarToken } from "../api.js";
import { confirmar } from "../modal.jsx";
import { Card } from "../ui.jsx";

export default function Config() {
  const [cfg, setCfg] = useState(null);
  const [chave, setChave] = useState("");
  const [novo, setNovo] = useState("");
  const [msg, setMsg] = useState("");
  const [encerrado, setEncerrado] = useState(false);
  const [permissao, setPermissao] = useState(typeof Notification !== "undefined" ? Notification.permission : "indisponivel");
  const [status, setStatus] = useState(null);
  const [backup, setBackup] = useState(null);
  const [restaurando, setRestaurando] = useState("");
  const [arquivoBackup, setArquivoBackup] = useState(null);

  useEffect(() => {
    api("/api/config").then(setCfg).catch((e) => setMsg(e.message));
  }, []);

  async function salvar(parcial, aviso = "Salvo.") {
    try {
      setCfg(await post("/api/config", parcial));
      setMsg(aviso);
    } catch (e) {
      setMsg("Erro: " + e.message);
    }
  }

  async function pedirPermissao() {
    if (typeof Notification === "undefined") return;
    setPermissao(await Notification.requestPermission());
  }

  async function testarVT() {
    try {
      const r = await testarVirusTotal();
      setMsg(r.ok ? r.msg : "Erro: " + (r.msg || "falha"));
    } catch (e) {
      setMsg("Erro: " + e.message);
    }
  }

  async function testarNotif() {
    try {
      const r = await testarNotificacao();
      setMsg(r.ok ? r.msg : "Erro: " + (r.msg || "falha"));
    } catch (e) {
      setMsg("Erro: " + e.message);
    }
  }

  async function fazerBackup() {
    try {
      const r = await exportarConfig();
      setBackup(r);
      setMsg("Backup exportado. Copie o JSON abaixo para salvar.");
    } catch (e) {
      setMsg("Erro: " + e.message);
    }
  }

  async function restaurarBackup() {
    if (!arquivoBackup) {
      setMsg("Selecione um arquivo de backup primeiro.");
      return;
    }
    const ok = await confirmar({
      titulo: "Restaurar backup de configurações?",
      texto: "Isso vai sobrescrever as configurações atuais (exceções, limite de CPU, varredura automática, etc.). Deseja continuar?",
      confirmar: "Restaurar",
      variante: "atencao",
    });
    if (!ok) return;
    try {
      setRestaurando("processando");
      const r = await importarConfig(arquivoBackup);
      setRestaurando("");
      setCfg(r.config || await api("/api/config"));
      setMsg("Configuracoes restauradas com sucesso.");
      setArquivoBackup(null);
    } catch (e) {
      setRestaurando("");
      setMsg("Erro: " + e.message);
    }
  }

  async function verificarStatus() {
    try {
      setStatus(await statusSistema());
    } catch (e) {
      setMsg("Erro: " + e.message);
    }
  }

  async function renovar() {
    try {
      const r = await renovarToken();
      setMsg("Token de sessao renovado.");
    } catch (e) {
      setMsg("Erro: " + e.message);
    }
  }

  async function encerrar() {
    const ok = await confirmar({
      titulo: "Encerrar o AmTech Cleaner?",
      texto: "O programa fecha por completo. O monitor em segundo plano e a varredura automática também param.",
      confirmar: "Encerrar",
      variante: "atencao",
    });
    if (!ok) return;
    try {
      await post("/api/sair");
    } catch {
      /* o servidor fecha antes de responder em alguns casos */
    }
    setEncerrado(true);
    window.close();
  }

  if (!cfg) return <p className="mut">{msg || "Carregando..."}</p>;
  const auto = cfg.auto;

  return (
    <>
      {msg && <div className="aviso-ok">{msg}</div>}

      <Card titulo="Varredura automática">
        <label className="linha">
          <input type="checkbox" checked={auto.ativo} onChange={(e) => salvar({ auto: { ativo: e.target.checked } })} />
          Varrer sozinho em segundo plano (enquanto o servidor estiver rodando)
        </label>
        <label className="linha">
          A cada
          <select value={auto.intervalo_min} onChange={(e) => salvar({ auto: { intervalo_min: Number(e.target.value) } })}>
            {[5, 15, 30, 60, 180, 360].map((m) => <option key={m} value={m}>{m} minutos</option>)}
          </select>
        </label>
        <label className="linha">
          <input type="checkbox" checked={auto.notificar} onChange={(e) => salvar({ auto: { notificar: e.target.checked } })} />
          Avisar com notificacao do Windows quando achar algo serio
        </label>
        <div className="linha">
          Avisos tambem no navegador (com o painel aberto): {permissao === "granted" ? "ativados" : permissao === "denied" ? "bloqueados no navegador" : "desativados"}
          {permissao === "default" && <button className="sec" onClick={pedirPermissao}>Ativar</button>}
          <button className="sec" onClick={testarNotif} style={{ marginLeft: 8 }}>Testar notificacao</button>
        </div>
        <p className="mut peq">
          Com a varredura automatica ligada, a verificacao de hardware tambem roda a cada 6 horas para alimentar o historico.
          O monitor de CPU alta (acima de 90% por mais de 2 minutos) fica sempre ativo.
        </p>
      </Card>

      <Card titulo="Sensibilidade">
        <label className="linha">
          Alertar processo com CPU acima de
          <input type="number" min="10" max="400" value={cfg.limite_cpu} style={{ width: 80 }}
                 onChange={(e) => setCfg({ ...cfg, limite_cpu: e.target.value })}
                 onBlur={(e) => salvar({ limite_cpu: Number(e.target.value) })} />
          % de um nucleo
        </label>
        <label className="linha">
          <input type="checkbox" checked={cfg.ignorar_assinados} onChange={(e) => salvar({ ignorar_assinados: e.target.checked })} />
          Nao alertar programas com assinatura digital valida em pastas incomuns
        </label>
      </Card>

      <Card titulo="VirusTotal">
        <p className="mut peq">
          Cadastre sua chave gratuita (virustotal.com, no perfil, em API key) para consultar arquivos suspeitos direto
          nos achados. A chave fica so no arquivo config.json deste computador.
        </p>
        <div className="linha">
          <span>Situacao: <b style={{ color: cfg.virustotal_configurada ? "var(--ok)" : "var(--mut)" }}>
            {cfg.virustotal_configurada ? "chave cadastrada" : "sem chave"}</b></span>
          {cfg.virustotal_configurada && <button className="sec" onClick={testarVT} style={{ marginLeft: 8 }}>Testar chave</button>}
        </div>
        <div className="linha">
          <input type="password" placeholder="Cole a chave aqui" value={chave} onChange={(e) => setChave(e.target.value)} style={{ flex: 1, minWidth: 200 }} />
          <button onClick={() => { salvar({ virustotal_key: chave }, "Chave salva."); setChave(""); }} disabled={!chave}>Salvar chave</button>
          {cfg.virustotal_configurada && <button className="sec" onClick={() => salvar({ virustotal_key: "" }, "Chave removida.")}>Remover</button>}
        </div>
      </Card>

      <Card titulo="Excecoes (caminhos ignorados na varredura)">
        <p className="mut peq">
          Qualquer programa cujo caminho contenha um destes trechos nao gera alerta de pasta ou CPU.
          Alertas de minerador conhecido nunca sao ignorados.
        </p>
        <div className="scroll">
          <table>
            <tbody>
              {cfg.ignorar.map((c) => (
                <tr key={c}>
                  <td style={{ wordBreak: "break-all" }}>{c}</td>
                  <td style={{ width: 90 }}>
                    <button className="sec" onClick={() => salvar({ ignorar: cfg.ignorar.filter((x) => x !== c) }, "Excecao removida.")}>Remover</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="linha">
          <input placeholder="Ex.: c:\\games\\minhapasta\\" value={novo} onChange={(e) => setNovo(e.target.value)} style={{ flex: 1, minWidth: 200 }} />
          <button disabled={!novo.trim()} onClick={() => { salvar({ ignorar: [...cfg.ignorar, novo] }, "Excecao adicionada."); setNovo(""); }}>Adicionar</button>
        </div>
      </Card>

      <Card titulo="Backup e restauracao">
        <p className="mut peq">
          Exporte suas configuracoes atuais para um arquivo JSON e importe depois em outro computador
          ou apos reinstalar o programa. Chaves sensiveis (VirusTotal) nao sao exportadas por seguranca.
        </p>
        <div className="acoes" style={{ marginTop: 8 }}>
          <button className="sec" onClick={fazerBackup}>Exportar configuracoes (JSON)</button>
          <input type="file" accept=".json" onChange={(e) => {
            const f = e.target.files?.[0];
            if (!f) return;
            const reader = new FileReader();
            reader.onload = (ev) => {
              try {
                setArquivoBackup(JSON.parse(ev.target.result));
                setMsg("Arquivo de backup carregado. Clique em Restaurar para aplicar.");
              } catch {
                setMsg("Arquivo JSON invalido.");
              }
            };
            reader.readAsText(f);
          }} style={{ marginLeft: 10 }} />
          <button disabled={!arquivoBackup || restaurando === "processando"} onClick={restaurarBackup}>
            {restaurando === "processando" ? "Restaurando..." : arquivoBackup ? "Restaurar backup" : "Restaurar backup"}
          </button>
        </div>
        {backup && (
          <div style={{ marginTop: 10 }}>
            <div className="mut peq">Backup gerado em {new Date().toLocaleString("pt-BR")}:</div>
            <pre style={{ background: "#111827", border: "1px solid #1f2937", borderRadius: 8, padding: 10, fontSize: 11, overflow: "auto", maxHeight: 200 }}>{JSON.stringify(backup, null, 2)}</pre>
          </div>
        )}
      </Card>

      <Card titulo="Status do servidor">
        <div className="acoes" style={{ marginTop: 8 }}>
          <button className="sec" onClick={verificarStatus}>Atualizar status</button>
          <button className="sec" onClick={renovar} style={{ marginLeft: 8 }}>Renovar token de sessao</button>
        </div>
        {status && (
          <div className="scroll">
            <table>
              <tbody>
                <tr><td>Versao</td><td>{status.versao}</td></tr>
                <tr><td>Porta</td><td>{status.porta}</td></tr>
                <tr><td>Administrador</td><td>{status.admin ? "Sim" : "Nao"}</td></tr>
                <tr><td>Uptime</td><td>{Math.floor(status.uptime_seg / 3600)}h {Math.floor((status.uptime_seg % 3600) / 60)}m {status.uptime_seg % 60}s</td></tr>
                <tr><td>CPU do servidor</td><td>{status.cpu.toFixed(0)}%</td></tr>
                <tr><td>RAM do servidor</td><td>{status.ram.toFixed(0)}%</td></tr>
                <tr><td>Hora do servidor</td><td>{status.hora}</td></tr>
              </tbody>
            </table>
          </div>
        )}
        {!status && <p className="mut peq">Clique em Atualizar status para ver as informacoes do servidor.</p>}
      </Card>

      <Card titulo="Aplicativo">
        {encerrado ? (
          <p style={{ color: "var(--ok)" }}>Encerrado. Pode fechar esta janela.</p>
        ) : (
          <div className="linha">
            <span className="mut peq" style={{ flex: 1, minWidth: 220 }}>
              Fechar a janela encerra o programa, a nao ser que a varredura automatica esteja ligada. Nesse caso ele
              continua em segundo plano ate voce encerrar aqui. Para abrir a janela de novo, abra o AmTech Cleaner normalmente.
            </span>
            <button className="perigo" onClick={encerrar}>Encerrar o AmTech Cleaner</button>
          </div>
        )}
      </Card>
    </>
  );
}
