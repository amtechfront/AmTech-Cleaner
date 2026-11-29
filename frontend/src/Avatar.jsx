import { useEffect, useId, useRef } from "react";

const semMovimento = () => typeof window !== "undefined" && !!window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

// o olho anda no máximo isto (em unidades do desenho) para não sair do triângulo
const ALCANCE = 5;

/**
 * Avatar do AmTechBot: o triângulo do Comandante, desenhado direto no SVG.
 *
 * - Respira devagar (CSS).
 * - O olho segue o mouse e olha para onde o assistente aponta (evento "amtech-olhar").
 * - Quando o app está trabalhando, um arco gira em volta do avatar e ele brilha na cor do estado.
 * - Quando está "falando" (balão digitando), o brilho fica âmbar.
 *
 * Toda a animação é CSS. O JS só mexe na posição do olho, e só quando o mouse anda.
 * A logo NÃO gira: antes ela girava inteira e ficava de cabeça para baixo.
 */
export default function Avatar({
  tamanho = 120,
  cor = "#22d3ee",
  rapido = false,
  trabalhando = false,
  falando = false,
  titulo = "",
  className = "",
}) {
  const id = useId().replace(/:/g, "");
  const raiz = useRef(null);
  const olho = useRef(null);
  const ocupado = trabalhando || rapido;

  useEffect(() => {
    if (semMovimento()) return undefined;
    const svg = raiz.current;
    const iris = olho.current;
    if (!svg || !iris) return undefined;

    let mouse = null; // ultima posicao do mouse
    let alvo = null; // ponto que o assistente quer olhar
    let ate = 0; // ate quando manter o olhar nesse ponto
    let quadro = 0;
    let volta = 0;

    const mover = () => {
      quadro = 0;
      const p = alvo && performance.now() < ate ? alvo : mouse;
      if (!p) return;
      const r = svg.getBoundingClientRect();
      if (!r.width) return;
      const dx = p.x - (r.left + r.width / 2);
      const dy = p.y - (r.top + r.height / 2);
      const d = Math.hypot(dx, dy) || 1;
      const f = Math.min(1, d / 240) * ALCANCE;
      iris.style.setProperty("--ix", ((dx / d) * f).toFixed(2));
      iris.style.setProperty("--iy", ((dy / d) * f).toFixed(2));
    };
    const agendar = () => {
      if (!quadro) quadro = requestAnimationFrame(mover);
    };
    const aoMouse = (e) => {
      mouse = { x: e.clientX, y: e.clientY };
      agendar();
    };
    const aoOlhar = (e) => {
      const { x, y, ms } = e.detail || {};
      clearTimeout(volta);
      if (ms > 0) {
        alvo = { x, y };
        ate = performance.now() + ms;
        volta = setTimeout(agendar, ms + 30); // depois do tempo, volta a seguir o mouse
      } else {
        alvo = null;
        ate = 0;
      }
      agendar();
    };

    window.addEventListener("mousemove", aoMouse, { passive: true });
    window.addEventListener("amtech-olhar", aoOlhar);
    return () => {
      window.removeEventListener("mousemove", aoMouse);
      window.removeEventListener("amtech-olhar", aoOlhar);
      cancelAnimationFrame(quadro);
      clearTimeout(volta);
    };
  }, []);

  const estado = ocupado ? "trabalhando" : falando ? "falando" : "";
  const dim = typeof tamanho === "number" ? `${tamanho}px` : tamanho;

  return (
    <svg
      ref={raiz}
      className={`av ${estado} ${className}`.trim()}
      style={{ width: dim, height: dim, "--av-cor": cor }}
      viewBox="0 0 200 200"
      {...(titulo ? { role: "img", "aria-label": titulo } : { "aria-hidden": "true" })}
    >
      <defs>
        <linearGradient id={`${id}-disco`} x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#22d3ee" />
          <stop offset="55%" stopColor="#3b82f6" />
          <stop offset="100%" stopColor="#6366f1" />
        </linearGradient>
      </defs>

      <g className="av-respira">
        <circle cx="100" cy="100" r="88" fill={`url(#${id}-disco)`} />
        <ellipse cx="100" cy="66" rx="52" ry="26" fill="#fff" opacity="0.14" />

        {/* circuitos laterais */}
        <path d="M30 100H64M136 100H170" stroke="#fff" strokeOpacity="0.38" strokeWidth="3" strokeLinecap="round" fill="none" />
        <circle cx="30" cy="100" r="4" fill="#fff" fillOpacity="0.5" />
        <circle cx="170" cy="100" r="4" fill="#fff" fillOpacity="0.5" />

        {/* antenas */}
        <path d="M70 66 58 44M130 66l12-22" stroke="#fff" strokeWidth="7" strokeLinecap="round" />
        <circle cx="58" cy="44" r="5" fill="#fff" />
        <circle cx="142" cy="44" r="5" fill="#fff" />

        {/* triangulo do Comandante */}
        <polygon points="100,40 140,160 60,160" fill="#fff" opacity="0.96" strokeLinejoin="round" stroke="#fff" strokeWidth="6" />

        {/* olho */}
        <g ref={olho} className="av-olho">
          <circle cx="100" cy="102" r="15" fill="#0ea5e9" />
          <circle cx="100" cy="102" r="7" fill="#0b1220" />
          <circle cx="103" cy="98.5" r="2.4" fill="#fff" />
        </g>
      </g>

      <circle cx="100" cy="100" r="94" className="av-anel" />
      <circle cx="100" cy="100" r="94" className="av-arco" pathLength="100" />
    </svg>
  );
}
