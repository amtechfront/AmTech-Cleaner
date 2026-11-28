import { useCallback, useEffect, useRef, useState } from "react";
import { api, post } from "./api.js";

export function useVivo() {
  const [dados, setDados] = useState(null);
  const [hist, setHist] = useState({ cpu: [], down: [], up: [] });
  const [erro, setErro] = useState(false);

  useEffect(() => {
    let ativo = true;
    async function buscar() {
      try {
        const d = await api("/api/live");
        if (!ativo) return;
        setDados(d);
        setErro(false);
        setHist((h) => ({
          cpu: [...h.cpu.slice(-59), d.cpu],
          down: [...h.down.slice(-59), d.down],
          up: [...h.up.slice(-59), d.up],
        }));
      } catch {
        if (ativo) setErro(true);
      }
    }
    buscar();
    const id = setInterval(buscar, 2000);
    return () => {
      ativo = false;
      clearInterval(id);
    };
  }, []);

  return { dados, hist, erro };
}

export function useAlertas() {
  const [info, setInfo] = useState({ alertas: [], nao_lidos: 0 });
  const ultimo = useRef(null);

  const carregar = useCallback(async () => {
    try {
      const d = await api("/api/alertas");
      setInfo(d);
      const maxId = d.alertas.reduce((m, a) => Math.max(m, a.id), 0);
      const podeAvisar = typeof Notification !== "undefined" && Notification.permission === "granted";
      if (ultimo.current !== null && maxId > ultimo.current && podeAvisar) {
        d.alertas
          .filter((a) => a.id > ultimo.current)
          .slice(0, 3)
          .forEach((a) => new Notification(`AmTech Cleaner: ${a.nivel}`, { body: a.texto }));
      }
      ultimo.current = maxId;
    } catch {
      /* servidor fora do ar: o aviso aparece na tela principal */
    }
  }, []);

  useEffect(() => {
    carregar();
    const id = setInterval(carregar, 15000);
    return () => clearInterval(id);
  }, [carregar]);

  const marcarLidos = async () => {
    await post("/api/alertas/lidos");
    carregar();
  };

  return { ...info, marcarLidos };
}
