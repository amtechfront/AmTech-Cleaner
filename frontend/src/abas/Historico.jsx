import { useEffect, useState } from "react";
import { api, listarAcoes } from "../api.js";
import { Card, Grafico, Tag, fmtData } from "../ui.jsx";

export default function Historico() {
  const [horas, setHoras] = useState(24);
  const [h, setH] = useState(null);
  const [chave, setChave] = useState("");
  const [dias, setDias] = useState(30);
  const [serie, setSerie] = useState([]);
  const [acoes, setAcoes] = useState([]);

  useEffect(() => {
    api(`/api/historico?horas=${horas}`).then(setH).catch(() => {});
  }, [horas]);

  useEffect(() => {
    if (!chave) {
      setSerie([]);
      return;
    }
    api(`/api/historico/metrica?chave=${encodeURIComponent(chave)}&dias=${dias}`)
      .then(setSerie)
      .catch(() => {});
  }, [chave, dias]);

  useEffect(() => {
    listarAcoes(50).then((r) => setAcoes(r.acoes ?? [])).catch(() => {});
  }, []);

  const am = h?.amostras ?? [];
  const serieDe = (campo) => am.map((a) => ({ x: a.ts, y: a[campo] }));

  return (
    <>
      <Card
        titulo="Período"
        acao={
          <select value={horas} onChange={(e) => setHoras(Number(e.target.value))}>
            <option value={6}>Últimas 6 horas</option>
            <option value={24}>Últimas 24 horas</option>
            <option value={72}>Últimos 3 dias</option>
            <option value={168}>Últimos 7 dias</option>
            <option value={720}>Últimos 30 dias</option>
          </select>
        }
      >
        <p className="mut peq">O painel registra uma amostra a cada 30 segundos enquanto o servidor está rodando.</p>
      </Card>

      <Card titulo="CPU"><Grafico pontos={serieDe("cpu")} max={100} unidade="%" /></Card>
      <Card titulo="Memória"><Grafico pontos={serieDe("ram")} max={100} unidade="%" cor="#a78bfa" /></Card>
      <Card titulo="Download (KB/s)"><Grafico pontos={serieDe("down")} unidade=" KB/s" cor="#22c55e" altura={100} /></Card>

      <Card
        titulo="Temperatura e desgaste ao longo do tempo"
        acao={
          <select value={dias} onChange={(e) => setDias(Number(e.target.value))}>
            <option value={7}>7 dias</option>
            <option value={30}>30 dias</option>
            <option value={90}>90 dias</option>
            <option value={365}>1 ano</option>
          </select>
        }
      >
        {(h?.metricas ?? []).length === 0 ? (
          <p className="mut">
            Ainda não há medições. Elas são salvas cada vez que você roda a verificação de hardware
            (e a cada 6 horas se a varredura automática estiver ligada).
          </p>
        ) : (
          <>
            <select value={chave} onChange={(e) => setChave(e.target.value)} style={{ marginBottom: 10, maxWidth: "100%" }}>
              <option value="">Escolha uma medição...</option>
              {h.metricas.map((m) => (
                <option key={m.chave} value={m.chave}>{m.chave} ({m.n} medições)</option>
              ))}
            </select>
            {chave && <Grafico pontos={serie.map((s) => ({ x: s.ts, y: s.valor }))} cor="#f59e0b" />}
          </>
        )}
      </Card>

      <Card titulo="Últimas varreduras de ameaças">
        {(h?.varreduras ?? []).length === 0 ? (
          <p className="mut">Nenhuma varredura registrada ainda.</p>
        ) : (
          <div className="scroll">
            <table>
              <thead><tr><th>Quando</th><th>Alto</th><th>Médio</th><th>Baixo</th></tr></thead>
              <tbody>
                {h.varreduras.map((v) => (
                  <tr key={v.ts}>
                    <td>{fmtData(v.ts)}</td>
                    <td>{v.altos > 0 ? <Tag classe="ALTO">{v.altos}</Tag> : 0}</td>
                    <td>{v.medios > 0 ? <Tag classe="MEDIO">{v.medios}</Tag> : 0}</td>
                    <td>{v.baixos}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <Card titulo="Historico de acoes">
        {acoes.length === 0 ? (
          <p className="mut">Nenhuma acao registrada ainda.</p>
        ) : (
          <div className="scroll">
            <table>
              <thead><tr><th style={{ width: 150 }}>Quando</th><th style={{ width: 140 }}>Tipo</th><th>Detalhe</th></tr></thead>
              <tbody>
                {acoes.map((a) => (
                  <tr key={a.ts + a.tipo}>
                    <td className="mut peq">{fmtData(a.ts)}</td>
                    <td className="mut peq">{a.tipo}</td>
                    <td>{a.detalhe}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </>
  );
}
