import { useCallback, useEffect, useRef, useState } from "react";
import { api, post } from "../api.js";
import { confirmar } from "../modal.jsx";
import { Card, Tag } from "../ui.jsx";

const ORDEM = ["Rede", "Reparo do Windows", "Atualizações", "Segurança", "Disco e desempenho", "Sistema"];
const ESTADOS = {
  rodando: ["EM EXECUÇÃO", "info"],
  concluido: ["CONCLUÍDO", "ok"],
  avisos: ["TERMINOU COM AVISOS", "atencao"],
  falhou: ["FALHOU", "critico"],
  cancelado: ["CANCELADO", "atencao"],
};

function tempo(seg) {
  const m = Math.floor(seg / 60);
  const s = seg % 60;
  return m ? `${m} min ${s}s` : `${s}s`;
}

function Execucao({ job, onCancelar, onFechar, onReiniciar }) {
  const caixa = useRef(null);
  useEffect(() => {
    if (caixa.current) caixa.current.scrollTop = caixa.current.scrollHeight;
  }, [job.saida]);

  const [rotulo, classe] = ESTADOS[job.estado] ?? [job.estado, "info"];
  const rodando = job.estado === "rodando";
  const pct = job.percent;

  return (
    <Card
      titulo={job.nome}
      acao={
        <span className="acoes" style={{ marginTop: 0 }}>
          <Tag classe={classe}>{rotulo}</Tag>
          {rodando && job.cancelavel && <button className="perigo" onClick={onCancelar}>Cancelar</button>}
          {!rodando && <button className="sec" onClick={onFechar}>Fechar resultado</button>}
        </span>
      }
    >
      <div className="mut peq">
        Tempo: {tempo(job.duracao)}
        {job.total_passos > 1 && ` · passo ${job.passo} de ${job.total_passos}`}
        {!rodando && job.codigo != null && job.codigo !== 0 && ` · código de saída ${job.codigo}`}
      </div>
      {rodando && (
        <div className={`barra ${pct == null ? "indef" : ""}`}>
          <div style={pct == null ? undefined : { width: `${pct}%` }} />
        </div>
      )}
      {rodando && pct != null && <div className="mut peq" style={{ marginTop: 4 }}>{pct}%</div>}
      <pre className="saida" ref={caixa}>{job.saida || "Aguardando saída..."}</pre>
      {job.estado === "concluido" && job.reinicia && (
        <div className="aviso-ok" style={{ marginTop: 12 }}>
          Para concluir, reinicie o PC.{" "}
          <button className="sec" style={{ marginLeft: 8 }} onClick={onReiniciar}>Reiniciar agora</button>
        </div>
      )}
    </Card>
  );
}

export default function Manutencao() {
  const [tarefas, setTarefas] = useState([]);
  const [job, setJob] = useState(null);
  const [msg, setMsg] = useState("");

  const carregar = useCallback(async () => {
    try {
      const d = await api("/api/manutencao");
      setTarefas(d.tarefas);
      setJob(d.job);
    } catch (e) {
      setMsg("Erro: " + e.message);
    }
  }, []);

  useEffect(() => {
    carregar();
  }, [carregar]);

  const rodando = job?.estado === "rodando";
  useEffect(() => {
    if (!rodando) return undefined;
    const id = setInterval(async () => {
      try {
        const d = await api("/api/manutencao/job");
        setJob(d.job);
      } catch {
        /* tenta de novo no proximo ciclo */
      }
    }, 1200);
    return () => clearInterval(id);
  }, [rodando]);

  async function executar(t) {
    const abrir = t.tipo === "abrir";
    const ok = await confirmar({
      titulo: abrir ? `Abrir "${t.nome}"?` : `Executar "${t.nome}"?`,
      texto: t.confirmar || t.descricao,
      detalhe: `Duração: ${t.duracao}`,
      confirmar: abrir ? "Abrir" : "Executar",
      variante: t.risco === "medio" ? "atencao" : "normal",
    });
    if (!ok) return;
    setMsg("");
    try {
      const r = await post("/api/manutencao/executar", { id: t.id });
      if (r.aberto) setMsg(`"${t.nome}" aberto.`);
      else setJob(r.job);
    } catch (e) {
      setMsg("Erro: " + e.message);
    }
  }

  async function cancelar() {
    try {
      await post("/api/manutencao/cancelar");
    } catch (e) {
      setMsg("Erro: " + e.message);
    }
  }

  async function reiniciar() {
    const ok = await confirmar({
      titulo: "Reiniciar o PC?",
      texto: "O PC reinicia em 60 segundos. Salve seu trabalho antes. Dá para cancelar logo depois.",
      confirmar: "Reiniciar",
      variante: "atencao",
    });
    if (!ok) return;
    try {
      const r = await post("/api/corrigir", { id: "reiniciar" });
      setMsg(r.msg + " Para cancelar, vá em Segurança > Corrigir ou rode 'shutdown /a'.");
    } catch (e) {
      setMsg("Erro: " + e.message);
    }
  }

  const grupos = ORDEM.map((cat) => [cat, tarefas.filter((t) => t.categoria === cat)]).filter(([, l]) => l.length);

  return (
    <>
      {msg && <div className={msg.startsWith("Erro") ? "aviso" : "aviso-ok"}>{msg}</div>}

      {job && (
        <Execucao job={job} onCancelar={cancelar} onFechar={() => setJob(null)} onReiniciar={reiniciar} />
      )}

      {grupos.map(([cat, lista]) => (
        <Card key={cat} titulo={cat}>
          {lista.map((t) => (
            <div className="tarefa" key={t.id}>
              <div>
                <h4>{t.nome}</h4>
                <p>{t.descricao}</p>
                <div className="tags">
                  <Tag classe="info">{t.duracao}</Tag>
                  {t.reinicia && <Tag classe="atencao">REINICIA O PC</Tag>}
                  {t.risco === "medio" && <Tag classe="atencao">RISCO MÉDIO</Tag>}
                </div>
                {!t.disponivel && <p style={{ marginTop: 6, color: "var(--warn)" }}>{t.motivo}</p>}
              </div>
              <button disabled={!t.disponivel || rodando} onClick={() => executar(t)}
                      data-ajuda={`${t.descricao} Leva ${t.duracao}.`} data-ajuda-titulo={t.nome}>
                {t.tipo === "abrir" ? "Abrir" : "Executar"}
              </button>
            </div>
          ))}
        </Card>
      ))}
      {tarefas.length === 0 && !msg && <p className="mut">Carregando...</p>}
    </>
  );
}
