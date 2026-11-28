/** Faz o olho do assistente olhar para um elemento (ou seletor) por alguns instantes. */
export function olharPara(alvo, ms = 1600) {
  if (typeof document === "undefined") return;
  const el = typeof alvo === "string" ? document.querySelector(alvo) : alvo;
  if (!el) return;
  const r = el.getBoundingClientRect();
  window.dispatchEvent(
    new CustomEvent("amtech-olhar", { detail: { x: r.left + r.width / 2, y: r.top + r.height / 2, ms } }),
  );
}

/** Solta o foco: o olho volta a seguir o mouse. */
export function pararDeOlhar() {
  if (typeof window === "undefined") return;
  window.dispatchEvent(new CustomEvent("amtech-olhar", { detail: { x: 0, y: 0, ms: 0 } }));
}
