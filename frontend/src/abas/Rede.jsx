import { useEffect, useState } from "react";
import { api } from "../api.js";
import { Botao, Card, Grafico, Tag } from "../ui.jsx";

export default function Rede({ vivo }) {
  const [d, setD] = useState(null);
  const [carregando, setCarregando] = useState(false);
  const [erro, setErro] = useState("");

  async function carregar() {
    setCarregando(true);
    setErro("");
    try {
      setD(await api("/api/rede"));
    } catch (e) {
      setErro(e.message);
    }
    setCarregando(false);
  }

  useEffect(() => {
    carregar();
  }, []);

  const { hist } = vivo;

  return (
    <>
      <Card titulo="Velocidade (últimos 2 minutos)">
        <div className="lbl" style={{ margin: "4px 0" }}>Download (KB/s)</div>
        <Grafico pontos={hist.down.map((y, i) => ({ x: i, y }))} unidade=" KB/s" cor="#22c55e" altura={100} />
        <div className="lbl" style={{ margin: "10px 0 4px" }}>Upload (KB/s)</div>
        <Grafico pontos={hist.up.map((y, i) => ({ x: i, y }))} unidade=" KB/s" cor="#f59e0b" altura={100} />
      </Card>

      <Card titulo="Conexões" acao={<Botao onClick={carregar} ocupado={carregando} rotulo="Atualizar" rotuloOcupado="Lendo..." />}>
        {erro && <p style={{ color: "var(--bad)" }}>{erro}</p>}
        {d?.erro === "permissao" && <p className="mut">Sem permissão para ler as conexões. Rode o programa como administrador.</p>}
        {d && !d.erro && (
          <>
            <div className="lbl" style={{ margin: "4px 0" }}>Quem mais fala com a internet</div>
            {d.resumo.length === 0 ? (
              <p className="mut">Nenhuma conexão externa agora.</p>
            ) : (
              <div className="scroll">
                <table>
                  <tbody>
                    {d.resumo.map((r) => (
                      <tr key={r.processo}><td>{r.processo}</td><td>{r.qtd} conexão(ões) externa(s)</td></tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            <div className="lbl" style={{ margin: "16px 0 4px" }}>
              Todas as conexões ({d.total}). Portas de mineração e destinos externos aparecem primeiro.
            </div>
            <div className="scroll">
              <table>
                <thead><tr><th>Processo</th><th>PID</th><th>Destino</th><th></th></tr></thead>
                <tbody>
                  {d.conexoes.map((c, i) => (
                    <tr key={i}>
                      <td>{c.processo}</td>
                      <td>{c.pid}</td>
                      <td>{c.remoto}</td>
                      <td>
                        {c.pool && <Tag classe="ALTO">PORTA DE POOL</Tag>}
                        {!c.pool && c.externo && <Tag classe="info">externo</Tag>}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="lbl" style={{ margin: "16px 0 4px" }}>Portas abertas para a rede (aceitando conexões de fora)</div>
            {d.escutando.length === 0 ? (
              <p className="mut">Nenhuma.</p>
            ) : (
              <div className="scroll">
                <table>
                  <thead><tr><th>Porta</th><th>Processo</th><th>PID</th></tr></thead>
                  <tbody>
                    {d.escutando.map((e, i) => (
                      <tr key={i}><td>{e.porta}</td><td>{e.processo}</td><td>{e.pid}</td></tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </>
        )}
      </Card>
    </>
  );
}
