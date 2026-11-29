import { useEffect, useRef } from "react";
import logo from "./logo-amtechbot.svg?url";

const semMovimento = () => typeof window !== "undefined" && !!window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

/**
 * Avatar com a logo do AmTechBot (triângulo do Comandante).
 * - Pulsa suavemente (respiração)
 * - Gira lentamente
 * - Fica mais intenso quando o app está trabalhando
 * - Íris muda de cor conforme o estado
 */
export default function Avatar({ tamanho = 120, cor = "#22d3ee", rapido = false, trabalhando = false, falando = false, className = "" }) {
  const svg = useRef(null);

  useEffect(() => {
    if (semMovimento()) return undefined;
    const el = svg.current;
    if (!el) return;

    // Animação de respiração (escala sutil)
    let quadro = 0;
    const laco = (agora) => {
      quadro = requestAnimationFrame(laco);
      const escala = 1 + Math.sin(agora / 1200) * 0.04;
      el.style.transform = `scale(${escala.toFixed(3)})`;

      if (trabalhando || rapido) {
        el.style.filter = `drop-shadow(0 0 16px ${cor}) brightness(1.2)`;
        el.style.animation = "girar 8s linear infinite";
      } else if (falando) {
        el.style.filter = `drop-shadow(0 0 20px #fbbf24) brightness(1.2)`;
        el.style.animation = "girar 4s linear infinite";
      } else {
        el.style.filter = "";
        el.style.animation = "girar 12s linear infinite";
      }
    };
    quadro = requestAnimationFrame(laco);
    return () => cancelAnimationFrame(quadro);
  }, [trabalhando, rapido, falando, cor]);

  return (
    <svg ref={svg} className={`av ${rapido ? "rapido" : ""} ${falando ? "falando" : ""} ${className}`}
         width={tamanho} height={tamanho} viewBox="0 0 200 200" role="img" aria-label="Assistente AmTech Cleaner">
      <defs>
        <radialGradient id="logoGrad" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor="#ffffff" stopOpacity="1" />
          <stop offset="100%" stopColor={cor} stopOpacity="0.15" />
        </radialGradient>
      </defs>

      <circle cx="100" cy="100" r="90" fill="url(#logoGrad)" />
      <image href={logo} x="20" y="20" width="160" height="160" preserveAspectRatio="xMidYMid meet" />
      <circle cx="100" cy="100" r="90" fill="none" stroke={cor} strokeWidth="2" opacity="0.6" />
    </svg>
  );
}
