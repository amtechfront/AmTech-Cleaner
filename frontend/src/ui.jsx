import { useId } from "react";
import { Icone } from "./icons.jsx";

export const ROTULO = { ok: "OK", info: "INFO", atencao: "ATENÇÃO", critico: "CRÍTICO" };
export const COR = { ok: "var(--ok)", info: "var(--ok)", atencao: "var(--warn)", critico: "var(--bad)" };

export function statusScan(scan) {
  if (!scan) return null;
  if (scan.achados.some((a) => a.nivel === "ALTO")) return "critico";
  if (scan.achados.some((a) => a.nivel === "MEDIO")) return "atencao";
  return "ok";
}

export function pontuacao(res) {
  const pesos = [
    [statusScan(res.scan), { critico: 40, atencao: 15 }],
    [res.saude?.status, { critico: 30, atencao: 10 }],
    [res.seg?.status, { critico: 30, atencao: 10 }],
  ];
  let feitos = 0;
  let nota = 100;
  for (const [st, pen] of pesos) {
    if (!st) continue;
    feitos++;
    nota -= pen[st] || 0;
  }
  return feitos ? Math.max(0, nota) : null;
}

export function corDaNota(nota) {
  if (nota == null) return "#22d3ee";
  if (nota >= 85) return "#34d399";
  if (nota >= 60) return "#fbbf24";
  return "#f87171";
}

export function Anel({ valor, cor }) {
  const r = 52;
  const c = 2 * Math.PI * r;
  const pct = valor == null ? 0 : valor / 100;
  return (
    <svg viewBox="0 0 128 128" className="anel" role="img" aria-label={valor == null ? "Saúde do PC ainda não verificada" : `Saúde do PC: ${valor} de 100`}>
      <circle cx="64" cy="64" r={r} className="anel-fundo" />
      <circle cx="64" cy="64" r={r} className="anel-valor" transform="rotate(-90 64 64)"
              style={{ stroke: cor, strokeDasharray: `${c * pct} ${c}` }} />
      <text x="64" y="62" textAnchor="middle" dominantBaseline="central" className="anel-num">{valor ?? "—"}</text>
      <text x="64" y="86" textAnchor="middle" className="anel-leg">{valor == null ? "" : "de 100"}</text>
    </svg>
  );
}

export function fmtBytes(n) {
  if (n == null) return "-";
  const u = ["B", "KB", "MB", "GB", "TB"];
  let i = 0;
  while (n >= 1024 && i < u.length - 1) {
    n /= 1024;
    i++;
  }
  return `${n.toFixed(i ? 1 : 0)} ${u[i]}`;
}

export const fmtData = (ts) =>
  new Date(ts * 1000).toLocaleString("pt-BR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });

export function Tag({ classe, children }) {
  return <span className={`tag ${classe}`}>{children}</span>;
}

export function Card({ titulo, acao, children, id, className = "" }) {
  return (
    <div className={`card ${className}`} id={id}>
      {(titulo || acao) && (
        <div className="row">
          <div className="card-t">{titulo}</div>
          {acao}
        </div>
      )}
      {children}
    </div>
  );
}

export function Metrica({ titulo, valor, unidade, cor, sub, icone }) {
  return (
    <div className="card tile">
      <div className="tile-top">
        <span className="lbl">{titulo}</span>
        {icone && <span className="tile-ic"><Icone nome={icone} tamanho={16} /></span>}
      </div>
      <div className="big" style={{ color: cor }}>{valor}{unidade && <span className="unidade">{unidade}</span>}</div>
      <div className="mut peq">{sub || "\u00a0"}</div>
    </div>
  );
}

export function Botao({ ocupado, rotulo, rotuloOcupado, ...resto }) {
  return (
    <button {...resto} disabled={ocupado || resto.disabled}>
      {ocupado && <span className="spin" />}
      {ocupado ? rotuloOcupado || "Aguarde..." : rotulo}
    </button>
  );
}

/** pontos: [{x, y}]. x pode ser timestamp (segundos) ou indice. */
export function Grafico({ pontos, max, unidade = "", cor = "#22d3ee", altura = 140 }) {
  const gid = "g" + useId().replace(/:/g, "");
  if (!pontos || pontos.length < 2) return <p className="mut">Ainda sem dados suficientes.</p>;
  const W = 600;
  const xs = pontos.map((p) => p.x);
  const x0 = Math.min(...xs);
  const x1 = Math.max(...xs);
  const ymax = max ?? Math.max(1, ...pontos.map((p) => p.y)) * 1.1;
  const px = (x) => ((x - x0) / (x1 - x0 || 1)) * W;
  const py = (y) => altura - (Math.min(y, ymax) / ymax) * altura;
  const linha = pontos.map((p) => `${px(p.x).toFixed(1)},${py(p.y).toFixed(1)}`).join(" ");
  const rot = (x) => (x > 1e9 ? fmtData(x) : "");
  return (
    <div>
      <svg className="graf" viewBox={`0 0 ${W} ${altura}`} preserveAspectRatio="none" style={{ height: altura }}
           role="img" aria-label={`Gráfico, último valor ${pontos[pontos.length - 1].y.toFixed(0)}${unidade}`}>
        <defs>
          <linearGradient id={gid} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor={cor} stopOpacity="0.28" />
            <stop offset="1" stopColor={cor} stopOpacity="0" />
          </linearGradient>
        </defs>
        {[0, 0.25, 0.5, 0.75, 1].map((f) => (
          <line key={f} x1="0" x2={W} y1={altura * f} y2={altura * f} className="graf-grade" />
        ))}
        <polygon points={`${linha} ${W},${altura} 0,${altura}`} fill={`url(#${gid})`} />
        <polyline points={linha} fill="none" stroke={cor} strokeWidth="2" vectorEffect="non-scaling-stroke" />
      </svg>
      <div className="eixo">
        <span>{rot(x0)}</span>
        <span>máx {ymax.toFixed(0)}{unidade}</span>
        <span>{rot(x1)}</span>
      </div>
    </div>
  );
}

export function SecoesLista({ dados, corrigir, ocupado }) {
  if (!dados) return <p className="mut">Nenhuma verificação feita ainda.</p>;
  return (
    <>
      <div className="mut peq">Verificado em {dados.hora}</div>
      {dados.secoes.map((sec) => (
        <div key={sec.titulo}>
          <div className="lbl" style={{ margin: "14px 0 4px" }}>{sec.titulo}</div>
          <div className="scroll">
            <table>
              <tbody>
                {sec.itens.map((it, i) => (
                  <tr key={i}>
                    <td style={{ width: 90 }}><Tag classe={it.status}>{ROTULO[it.status]}</Tag></td>
                    <td>{it.nome}</td>
                    <td>
                      {it.valor}
                      {it.dica && <div className="dica">{it.dica}</div>}
                      {corrigir && it.correcao && (
                        <div className="acoes">
                          <button className="sec" disabled={ocupado} onClick={() => corrigir(it.correcao)}
                                  data-ajuda={it.correcao.confirmar} data-ajuda-titulo={it.correcao.rotulo}>
                            {it.correcao.rotulo}
                          </button>
                        </div>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ))}
    </>
  );
}
