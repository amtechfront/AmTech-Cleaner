import { useEffect, useState } from "react";
import { Anel, Botao, Card, COR, Grafico, Metrica, ROTULO, Tag, fmtData, pontuacao, statusScan } from "../ui.jsx";
import { Icone } from "../icons.jsx";
import { statusSistema } from "../api.js";

const carregando = <span className="skeleton" aria-label="Carregando" />;

const dois = (n) => String(n).padStart(2, "0");
const fmtUptime = (seg) => `${Math.floor(seg / 3600)}h ${dois(Math.floor((seg % 3600) / 60))}m ${dois(seg % 60)}s`;

function resumoGeral(res) {
  const nota = pontuacao(res);
  const feitos = [res.scan, res.saude, res.seg].filter(Boolean).length;
  if (nota == null) {
    return { nota, cor: "var(--mut)", titulo: "Ainda não verificado",
             texto: "Rode a verificação completa para ver a saúde do seu computador.", feitos };
  }
  if (nota >= 85) return { nota, cor: COR.ok, titulo: "Tudo certo", texto: "Nenhum problema relevante encontrado.", feitos };
  if (nota >= 60) return { nota, cor: COR.atencao, titulo: "Precisa de atenção", texto: "Há itens que vale a pena revisar.", feitos };
  return { nota, cor: COR.critico, titulo: "Ação necessária", texto: "Foram encontrados problemas sérios. Veja os detalhes.", feitos };
}

export default function Visao({ vivo, res, alertas, naoLidos, marcarLidos, rodarTudo, rodandoTudo, ir }) {
  const { dados, hist } = vivo;
  const pool = dados?.pool;
  const g = resumoGeral(res);
  const [statusServ, setStatusServ] = useState(null);

  useEffect(() => {
    statusSistema().then(setStatusServ).catch(() => {});
  }, []);

  const status = [
    ["Ameaças", "escudo", "seguranca", statusScan(res.scan), res.scan?.hora],
    ["Hardware", "chip", "hardware", res.saude?.status, res.saude?.hora],
    ["Segurança do Windows", "cadeado", "seguranca", res.seg?.status, res.seg?.hora],
  ];

  return (
    <>
      <section className="card hero">
        <Anel valor={g.nota} cor={g.cor} />
        <div className="hero-txt">
          <h2 style={{ color: g.cor === "var(--mut)" ? "var(--tx)" : g.cor }}>{g.titulo}</h2>
          <p>{rodandoTudo ? "Verificando o seu computador..." : g.texto}</p>
          <p className="mut peq">Baseado em {g.feitos} de 3 verificações.</p>
          <Botao onClick={rodarTudo} ocupado={rodandoTudo} rotulo="Verificação completa" rotuloOcupado="Verificando..." />
        </div>
      </section>

      <div className="grid3">
        {status.map(([nome, icone, aba, st, hora]) => (
          <div className={`card tile${st ? ` st-${st}` : ""}`} key={nome}>
            <div className="tile-top">
              <span className="lbl">{nome}</span>
              <span className="tile-ic"><Icone nome={icone} tamanho={16} /></span>
            </div>
            <div style={{ margin: "6px 0" }}>
              <Tag classe={st || "info"}>{st ? ROTULO[st] : "NÃO VERIFICADO"}</Tag>
            </div>
            <div className="mut peq">{hora ? `Última: ${hora}` : "Nenhuma verificação ainda"}</div>
            <button className="sec" style={{ marginTop: 10 }} onClick={() => ir(aba)}>Ver detalhes</button>
          </div>
        ))}
      </div>

      <div className="grid">
        <Metrica titulo="CPU" icone="chip" valor={dados ? `${dados.cpu.toFixed(0)}%` : carregando} />
        <Metrica titulo="Memória" icone="memoria" valor={dados ? `${dados.ram.toFixed(0)}%` : carregando} />
        <Metrica titulo="Rede (download)" icone="rede" valor={dados ? dados.down.toFixed(0) : carregando}
                 unidade={dados ? "KB/s" : undefined} sub={dados ? `Upload: ${dados.up.toFixed(0)} KB/s` : ""} />
        <Metrica titulo="Portas de mineração" icone="alerta"
                 valor={pool == null ? carregando : pool < 0 ? "sem permissão" : pool}
                 cor={pool > 0 ? "var(--bad)" : undefined} sub="conexões ativas" />
      </div>

      <Card titulo="CPU (últimos 2 minutos)">
        <Grafico pontos={hist.cpu.map((y, i) => ({ x: i, y }))} max={100} unidade="%" />
      </Card>

      <Card
        titulo={`Alertas recentes${naoLidos ? ` · ${naoLidos} novo(s)` : ""}`}
        acao={naoLidos > 0 && <button className="sec" onClick={marcarLidos}>Marcar como lidos</button>}
      >
        {alertas.length === 0 ? (
          <p className="mut">Nenhum alerta até agora.</p>
        ) : (
          <div className="scroll">
            <table>
              <tbody>
                {alertas.slice(0, 10).map((a) => (
                  <tr key={a.id} style={{ opacity: a.lido ? 0.6 : 1 }}>
                    <td style={{ width: 90 }}><Tag classe={a.nivel}>{a.nivel}</Tag></td>
                    <td>{a.texto}</td>
                    <td style={{ width: 120 }} className="mut peq">{fmtData(a.ts)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <Card titulo="Processos que mais usam CPU agora">
        <div className="scroll">
          <table>
            <thead><tr><th>Processo</th><th>PID</th><th>CPU</th><th>RAM</th></tr></thead>
            <tbody>
              {(dados?.top ?? []).map((p) => (
                <tr key={p.pid}>
                  <td>{p.nome}</td><td>{p.pid}</td><td>{p.cpu.toFixed(1)}%</td><td>{p.ram.toFixed(0)} MB</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      {statusServ && typeof statusServ.cpu === "number" && (
        <Card titulo="Servidor AmTech Cleaner">
          <div className="scroll">
            <table>
              <tbody>
                <tr><td>Versão</td><td>{statusServ.versao}</td></tr>
                <tr><td>Administrador</td><td>{statusServ.admin ? "Sim" : "Não"}</td></tr>
                <tr><td>Uptime</td><td>{fmtUptime(statusServ.uptime_seg)}</td></tr>
                <tr><td>CPU do servidor</td><td>{statusServ.cpu.toFixed(0)}%</td></tr>
                <tr><td>RAM do servidor</td><td>{statusServ.ram.toFixed(0)}%</td></tr>
                <tr><td>Hora do servidor</td><td>{statusServ.hora}</td></tr>
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </>
  );
}
