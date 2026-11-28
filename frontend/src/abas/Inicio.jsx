import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Icone } from "../icons.jsx";
import { acima, calcular, chip, tamanhoArea, trilhas } from "../orbita.js";
import { olharPara, pararDeOlhar } from "../assistente.js";
import { registrarSlot } from "../slots.js";
import { COR, ROTULO, corDaNota, pontuacao, statusScan } from "../ui.jsx";

// ordem = ordem dos encaixes: 2 na orbita interna, 3 na do meio, 5 na externa
const MODULOS = [
  { id: "verificar", rotulo: "Verificar tudo", icone: "radar", acao: "rodar",
    desc: "Roda de uma vez a varredura de ameaças, a saúde do hardware e a segurança do Windows, e calcula a nota." },
  { id: "seguranca", rotulo: "Segurança", icone: "escudo", aba: "seguranca",
    desc: "Procura mineradores e programas suspeitos, confere o Windows e deixa você corrigir o que achar." },
  { id: "hardware", rotulo: "Hardware", icone: "chip", aba: "hardware",
    desc: "Saúde de discos e memória, temperaturas e erros do sistema." },
  { id: "manutencao", rotulo: "Manutenção", icone: "ferramenta", aba: "manutencao",
    desc: "Reparos do Windows sem abrir o terminal: DNS, SFC, DISM, winget e MRT." },
  { id: "limpeza", rotulo: "Limpeza", icone: "lixeira", aba: "limpeza",
    desc: "Apaga arquivos temporários e mostra o que mais ocupa espaço." },
  { id: "rede", rotulo: "Rede", icone: "globo", aba: "rede",
    desc: "Quem usa a internet, a velocidade e as portas abertas." },
  { id: "visao", rotulo: "Visão geral", icone: "painel", aba: "visao",
    desc: "Painel com CPU, memória, rede e os alertas recentes." },
  { id: "historico", rotulo: "Histórico", icone: "grafico", aba: "historico",
    desc: "Como CPU, memória, temperatura e discos mudaram ao longo do tempo." },
  { id: "relatorio", rotulo: "Relatório", icone: "arquivo", aba: "relatorio",
    desc: "Resumo completo para imprimir ou salvar em PDF." },
  { id: "config", rotulo: "Configurações", icone: "ajustes", aba: "config",
    desc: "Varredura automática, notificações, VirusTotal e exceções." },
];

const PIOR = { critico: 2, atencao: 1, ok: 0, info: 0 };

function statusDe(id, res) {
  if (id === "hardware") return res.saude?.status ?? null;
  if (id === "seguranca") {
    const lista = [statusScan(res.scan), res.seg?.status].filter(Boolean);
    return lista.length ? lista.sort((a, b) => PIOR[b] - PIOR[a])[0] : null;
  }
  return null;
}

function subDe(id, res, vivo, nota) {
  const d = vivo.dados;
  const st = statusDe(id, res);
  if (id === "seguranca" || id === "hardware") return st ? ROTULO[st] : "";
  if (id === "visao") return d ? `CPU ${d.cpu.toFixed(0)}%` : "";
  if (id === "rede") return d ? `↓ ${d.down.toFixed(0)} KB/s` : "";
  if (id === "verificar") return nota != null ? `nota ${nota}` : "rodar";
  return "";
}

function direcao(ang, abaixoNoEixo) {
  if (abaixoNoEixo) return "r"; // a legenda do modulo de baixo vai para o lado, senao a janela a corta
  const c = Math.cos((ang * Math.PI) / 180);
  const s = Math.sin((ang * Math.PI) / 180);
  if (c > 0.45) return "r";
  if (c < -0.45) return "l";
  return s < 0 ? "t" : "b";
}

function useArea(ref) {
  const [area, setArea] = useState({ w: 0, h: 0, disp: 0 });
  const medir = useCallback(() => {
    const el = ref.current;
    if (!el) return;
    const disp = el.clientWidth;
    const altura = Math.max(440, window.innerHeight - 175);
    const { w, h } = tamanhoArea(disp, altura);
    setArea((a) => (Math.abs(a.w - w) < 1 && Math.abs(a.h - h) < 1 && a.disp === disp ? a : { w, h, disp }));
  }, [ref]);

  useEffect(() => {
    medir();
    window.addEventListener("resize", medir);
    let ro;
    if (typeof ResizeObserver !== "undefined" && ref.current) {
      ro = new ResizeObserver(medir);
      ro.observe(ref.current);
    }
    return () => {
      window.removeEventListener("resize", medir);
      ro?.disconnect();
    };
  }, [medir, ref]);
  return area;
}

export default function Inicio({ vivo, res, rodarTudo, rodandoTudo, ir, naoLidos }) {
  const caixa = useRef(null);
  const botoes = useRef([]);
  const [ativo, setAtivo] = useState(null);
  const area = useArea(caixa);
  const nota = pontuacao(res);
  const refHub = useCallback((el) => registrarSlot("hub", el), []);

  const estreito = area.disp > 0 && area.disp < 700;
  const L = useMemo(() => (area.w && !estreito ? calcular(area.w, area.h) : null), [area.w, area.h, estreito]);
  const T = useMemo(() => (L ? trilhas(L) : []), [L]);
  const C = useMemo(() => (L ? chip(L) : null), [L]);
  const usados = useMemo(() => new Set(T.map((t) => t.pinoIdx)), [T]);

  useEffect(() => {
    document.body.classList.add("hub-ativo");
    return () => {
      document.body.classList.remove("hub-ativo");
      pararDeOlhar();
    };
  }, []);

  // sem o painel em orbita (tela estreita), o avatar fica no menu
  useEffect(() => {
    if (!L) registrarSlot("hub", null);
  }, [L]);

  const entrar = (i) => {
    setAtivo(i);
    if (botoes.current[i]) olharPara(botoes.current[i].querySelector(".modulo-bola") || botoes.current[i], 600000);
  };
  const sair = () => {
    setAtivo(null);
    pararDeOlhar();
  };
  const acionar = (m) => (m.acao === "rodar" ? rodarTudo() : ir(m.aba));

  const infoNota = (
    <div className="hub-nota">
      <span className="lbl">Saúde do PC</span>
      <div className="hub-nota-n" style={{ color: corDaNota(nota) }}>
        {nota ?? "—"}
        {nota != null && <small>/100</small>}
      </div>
      <div className="mut peq">
        {nota == null
          ? "Ainda não verificado. Passe pelo módulo “Verificar tudo”."
          : nota >= 85 ? "Tudo certo" : nota >= 60 ? "Precisa de atenção" : "Ação necessária"}
      </div>
    </div>
  );

  return (
    <div ref={caixa} className="hub-caixa">
      {!L && area.disp > 0 && (
        <div className="hub-lista">
          {infoNota}
          {MODULOS.map((m) => (
            <button key={m.id} className="hub-item" data-sem-ajuda onClick={() => acionar(m)}>
              <Icone nome={m.icone} tamanho={22} />
              <span><b>{m.rotulo}</b><small>{m.desc}</small></span>
            </button>
          ))}
        </div>
      )}

      {L && (
        <div className="hub" style={{ width: L.w, height: L.h }}>
          <svg className="hub-svg" width={L.w} height={L.h} viewBox={`0 0 ${L.w} ${L.h}`} aria-hidden="true">
            <defs>
              <radialGradient id="hub-brilho">
                <stop offset="0" stopColor="#22d3ee" stopOpacity="0.16" />
                <stop offset="0.55" stopColor="#6366f1" stopOpacity="0.06" />
                <stop offset="1" stopColor="#6366f1" stopOpacity="0" />
              </radialGradient>
              {ativo != null && (
                <linearGradient id={`fio-g${ativo}`} gradientUnits="userSpaceOnUse"
                                x1={T[ativo].pino.x} y1={T[ativo].pino.y} x2={L.nos[ativo].x} y2={L.nos[ativo].y}>
                  <stop offset="0" stopColor="#22d3ee" />
                  <stop offset="1" stopColor="#a5b4fc" />
                </linearGradient>
              )}
            </defs>
            <ellipse cx={L.cx} cy={L.cy} rx={L.u * 9.5 * 1.618} ry={L.u * 9.5} fill="url(#hub-brilho)" />
            <path d={L.espiral} className="espiral" />
            {L.aneis.map((a, k) => (
              <ellipse key={k} cx={L.cx} cy={L.cy} rx={a.rx} ry={a.ry} className={`anel-orb anel-${k}`} />
            ))}
            <polygon className="chip-corpo" points={C.vertices.map((v) => `${v.x.toFixed(1)},${v.y.toFixed(1)}`).join(" ")} />
            {C.pinos.map((p, j) => (usados.has(j) ? null : <circle key={`p${j}`} cx={p.x} cy={p.y} r={Math.max(2.4, L.u * 0.08)} className="pad" />))}
            {T.map((t, i) => (
              <g key={i}>
                <path d={t.d} className={`fio ${ativo === i ? "apagado" : ""}`} pathLength="1" />
                <circle cx={t.via.x} cy={t.via.y} r={Math.max(2.4, L.u * 0.09)} className="via" />
                <circle cx={t.pino.x} cy={t.pino.y} r={Math.max(3, L.u * 0.12)} className={`pino ${ativo === i ? "ativo" : ""}`} />
              </g>
            ))}
            {ativo != null && (
              <g key={`a${ativo}`}>
                <path d={T[ativo].d} className="fio-ativo" pathLength="1" stroke={`url(#fio-g${ativo})`} />
                <path d={T[ativo].d} className="fio-pulso" pathLength="1" />
                <circle cx={T[ativo].via.x} cy={T[ativo].via.y} r={Math.max(3, L.u * 0.12)} className="via ativa" />
              </g>
            )}
          </svg>

          <div ref={refHub} className="slot-hub" style={{ left: L.cx - L.avatar / 2, top: L.cy - L.avatar / 2, width: L.avatar, height: L.avatar }} />
          {infoNota}

          {MODULOS.map((m, i) => {
            const n = L.nos[i];
            const st = statusDe(m.id, res);
            const rodando = m.acao === "rodar" && rodandoTudo;
            const larg = L.u * 3.3;
            return (
              <button
                key={m.id}
                ref={(el) => (botoes.current[i] = el)}
                className={`modulo ${acima(L, n) ? "acima" : ""} ${st ? `st-${st}` : ""} ${ativo === i ? "ativo" : ""}`}
                style={{ left: n.x - larg / 2, ...(acima(L, n) ? { bottom: L.h - (n.y + L.raioNo) } : { top: n.y - L.raioNo }), width: larg, "--r": `${L.raioNo * 2}px`, "--fs": `${Math.min(14, Math.max(11, L.u * 0.4))}px`, "--i": i }}
                data-sem-ajuda
                aria-label={`${m.rotulo}. ${m.desc}`}
                onMouseEnter={() => entrar(i)}
                onMouseLeave={sair}
                onFocus={() => entrar(i)}
                onBlur={sair}
                onClick={() => acionar(m)}
              >
                <span className="modulo-bola">
                  {rodando ? <span className="spin" /> : <Icone nome={m.icone} tamanho={Math.round(L.u * 0.85)} />}
                  {m.id === "visao" && naoLidos > 0 && <i className="modulo-badge">{naoLidos}</i>}
                </span>
                <span className="modulo-nome">{rodando ? "Verificando…" : m.rotulo}</span>
                <span className="modulo-sub" style={st ? { color: COR[st] } : undefined}>{subDe(m.id, res, vivo, nota)}</span>
                {ativo === i && (
                  <span className={`tip tip-${direcao(n.ang, Math.abs(n.x - L.cx) < 1 && n.y > L.cy)}`}>
                    <b>{m.rotulo}</b>
                    {m.desc}
                  </span>
                )}
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}
