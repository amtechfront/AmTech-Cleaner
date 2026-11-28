import { useEffect, useRef } from "react";
import logo from "./logo-amtechbot.svg?url";

const semMovimento = () => typeof window !== "undefined" && !!window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

/**
 * Avatar com a logo do AmTechBot (triangulo).
 * - pulsa suavemente e fica mais intenso quando o app esta trabalhando
 */
export default function Avatar({ tamanho = 120, cor = "#22d3ee", rapido = false, trabalhando = false, falando = false, className = "" }) {
  const svg = useRef(null);

  useEffect(() => {
    if (semMovimento()) return undefined;
    const el = svg.current;
    if (!el) return;
    let quadro = 0;
    const laco = (agora) => {
      quadro = requestAnimationFrame(laco);
      const escala = 1 + Math.sin(agora / 900) * 0.03;
      el.style.transform = `scale(${escala.toFixed(3)})`;
      if (trabalhando || rapido) el.style.filter = `drop-shadow(0 0 12px ${cor}) brightness(1.15)`;
      else el.style.filter = "";
    };
    quadro = requestAnimationFrame(laco);
    return () => cancelAnimationFrame(quadro);
  }, [trabalhando, rapido, cor]);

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
