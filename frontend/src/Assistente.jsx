import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import Avatar from "./Avatar.jsx";
import { olharPara } from "./assistente.js";
import { resolver } from "./ajuda.js";
import { registrarSlot } from "./slots.js";

const SAUDACAO = {
  titulo: "Modo ajuda ligado",
  texto: "Passe o mouse sobre qualquer botão, cartão ou etiqueta e eu explico para que serve. Clique em mim de novo para desligar.",
};
const DESPEDIDA = { titulo: "Modo ajuda desligado", texto: "Tudo bem! Se precisar de mim, é só clicar aqui." };

const semMovimento = () => !!window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

function lerPreferencia() {
  try {
    return localStorage.getItem("amtech_ajuda") === "1";
  } catch {
    return false;
  }
}
function gravarPreferencia(v) {
  try {
    localStorage.setItem("amtech_ajuda", v ? "1" : "0");
  } catch {
    /* sem armazenamento: so nao lembra da escolha */
  }
}

function useDigitando(texto) {
  const [n, setN] = useState(0);
  useEffect(() => {
    setN(0);
    if (!texto) return undefined;
    const id = setInterval(() => setN((v) => (v >= texto.length ? v : v + 2)), 18);
    return () => clearInterval(id);
  }, [texto]);
  return [texto ? texto.slice(0, n) : "", texto ? n < texto.length : false];
}

export default function Assistente({ cor, rapido }) {
  const [ligado, setLigado] = useState(lerPreferencia);
  const [msg, setMsg] = useState(null);
  const [trabalhando, setTrabalhando] = useState(false);
  const [pos, setPos] = useState({ left: 0, top: 0, seta: 26 });
  const botao = useRef(null);
  const alvoAtual = useRef(null);
  const esconder = useRef(null);
  const [digitado, digitando] = useDigitando(msg?.texto);
  const refLateral = useCallback((el) => registrarSlot("lateral", el), []);

  const mostrar = useCallback((m, ms) => {
    clearTimeout(esconder.current);
    setMsg(m);
    if (ms) esconder.current = setTimeout(() => setMsg(null), ms);
  }, []);

  const limparAlvo = useCallback(() => {
    alvoAtual.current?.classList.remove("ajuda-alvo");
    alvoAtual.current = null;
  }, []);

  const alternar = () => {
    const v = !ligado;
    setLigado(v);
    gravarPreferencia(v);
    limparAlvo();
    mostrar(v ? SAUDACAO : DESPEDIDA, v ? 7000 : 2800);
  };

  useEffect(() => {
    document.body.classList.toggle("modo-ajuda", ligado);
    return () => document.body.classList.remove("modo-ajuda");
  }, [ligado]);

  // explicacoes ao passar o mouse (modo ajuda)
  useEffect(() => {
    if (!ligado) return undefined;
    const aoPassar = (e) => {
      const r = resolver(e.target);
      const el = r ? r.el : null;
      if (el === alvoAtual.current) return;
      limparAlvo();
      if (!r) {
        clearTimeout(esconder.current);
        esconder.current = setTimeout(() => setMsg(null), 700);
        return;
      }
      alvoAtual.current = el;
      el.classList.add("ajuda-alvo");
      mostrar({ titulo: r.titulo, texto: r.texto });
      olharPara(el, 2500);
    };
    const aoSair = (e) => {
      if (e.relatedTarget) return;
      limparAlvo();
      clearTimeout(esconder.current);
      esconder.current = setTimeout(() => setMsg(null), 700);
    };
    document.addEventListener("mouseover", aoPassar);
    document.addEventListener("mouseout", aoSair);
    return () => {
      document.removeEventListener("mouseover", aoPassar);
      document.removeEventListener("mouseout", aoSair);
      limparAlvo();
    };
  }, [ligado, limparAlvo, mostrar]);

  // o olho acompanha os cliques
  useEffect(() => {
    const aoClicar = (e) => {
      const el = e.target.closest?.("button, a, select, input, label");
      if (el && !botao.current?.contains(el)) olharPara(el, 1500);
    };
    document.addEventListener("click", aoClicar, true);
    return () => document.removeEventListener("click", aoClicar, true);
  }, []);

  // trabalho em andamento em qualquer aba (botao ocupado ou barra de progresso)
  useEffect(() => {
    const id = setInterval(() => setTrabalhando(!!document.querySelector(".spin, .barra")), 600);
    return () => clearInterval(id);
  }, []);

  // balao ao lado do botao de ajuda
  useLayoutEffect(() => {
    if (!msg || !botao.current) return;
    const r = botao.current.getBoundingClientRect();
    if (window.innerWidth <= 880) {
      setPos({ left: 12, top: r.bottom + 12, seta: 0 });
    } else {
      const top = Math.max(10, r.top - 6);
      setPos({ left: r.right + 18, top, seta: Math.max(8, r.top + r.height / 2 - top - 7) });
    }
  }, [msg]);

  return (
    <>
      <div className="marca">
        <div className="slot-lat" ref={refLateral}>
          <button ref={botao} className="av-btn" onClick={alternar} aria-pressed={ligado}
                  aria-label={ligado ? "Desligar o modo ajuda" : "Ligar o modo ajuda"}
                  title={ligado ? "Modo ajuda ligado" : "Clique para ligar o modo ajuda"}
                  data-ajuda="Eu sou o assistente do AmTech Cleaner. Clique em mim para ligar ou desligar o modo ajuda."
                  data-ajuda-titulo="Assistente">
            <Avatar tamanho="100%" cor={cor} rapido={rapido || trabalhando} trabalhando={trabalhando} falando={digitando} />
          </button>
        </div>
        <div>
          <b>AmTech Cleaner</b>
          <span>Proteção e desempenho</span>
        </div>
      </div>

      {msg && (
        <div className="balao" role="status" style={{ left: pos.left, top: pos.top, "--seta": `${pos.seta}px` }}>
          <div className="balao-t">{msg.titulo}</div>
          <div className="balao-x">
            {digitado}
            {digitando && <span className="cursor" />}
          </div>
        </div>
      )}
    </>
  );
}
