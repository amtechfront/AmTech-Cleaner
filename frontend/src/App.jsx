import { useEffect, useRef, useState } from "react";
import { api } from "./api.js";
import { useAlertas, useVivo } from "./hooks.js";
import Assistente from "./Assistente.jsx";
import { olharPara } from "./assistente.js";
import { ModalHost } from "./modal.jsx";
import { Icone } from "./icons.jsx";
import { corDaNota, pontuacao } from "./ui.jsx";
import Visao from "./abas/Visao.jsx";
import Seguranca from "./abas/Seguranca.jsx";
import Hardware from "./abas/Hardware.jsx";
import Rede from "./abas/Rede.jsx";
import Historico from "./abas/Historico.jsx";
import Limpeza from "./abas/Limpeza.jsx";
import Manutencao from "./abas/Manutencao.jsx";
import Relatorio from "./abas/Relatorio.jsx";
import Config from "./abas/Config.jsx";
import Chat from "./Chat.jsx";

const ABAS = [
  ["visao", "Visão geral", "painel", "Estado atual do seu computador"],
  ["seguranca", "Segurança", "escudo", "Ameaças, mineradores e proteção do Windows"],
  ["hardware", "Hardware", "chip", "Discos, memória, temperaturas e erros do sistema"],
  ["rede", "Rede", "globo", "Conexões, velocidade e portas abertas"],
  ["historico", "Histórico", "grafico", "Evolução do desempenho e da saúde ao longo do tempo"],
  ["limpeza", "Limpeza", "lixeira", "Libere espaço removendo arquivos temporários"],
  ["manutencao", "Manutenção", "ferramenta", "Comandos de reparo, rede e atualização sem abrir o terminal"],
  ["relatorio", "Relatório", "arquivo", "Resumo completo para imprimir ou salvar em PDF"],
  ["config", "Configurações", "ajustes", "Varredura automática, notificações e exceções"],
];

export default function App() {
  const lerHash = () => {
    const h = window.location.hash.slice(1);
    return ABAS.some(([id]) => id === h) ? h : "visao";
  };

  // ---------- tema (dark/claro) persistente ----------
  const [tema, setTema] = useState(() => {
    try {
      const salvo = localStorage.getItem("amtech_tema");
      if (salvo) return salvo;
      return window.matchMedia?.("(prefers-color-scheme: light)").matches ? "claro" : "escuro";
    } catch { return "escuro"; }
  });

  useEffect(() => {
    document.documentElement.setAttribute("data-tema", tema === "claro" ? "claro" : "");
    try { localStorage.setItem("amtech_tema", tema); } catch {}
  }, [tema]);

  const alternarTema = () => setTema(t => t === "escuro" ? "claro" : "escuro");

  const [aba, setAba] = useState(lerHash);
  const [res, setRes] = useState({ scan: null, saude: null, seg: null });
  const [rodandoTudo, setRodandoTudo] = useState(false);
  const [info, setInfo] = useState(null);
  const vivo = useVivo();
  const alertas = useAlertas();

  useEffect(() => {
    api("/api/info").then(setInfo).catch(() => {});
    // avisa o servidor quando a janela fecha (ele encerra se nao houver varredura automatica)
    const f = () => navigator.sendBeacon?.("/api/fechando");
    window.addEventListener("pagehide", f);
    return () => window.removeEventListener("pagehide", f);
  }, []);

  useEffect(() => {
    const f = () => setAba(lerHash());
    window.addEventListener("hashchange", f);
    return () => window.removeEventListener("hashchange", f);
  }, []);

  const ir = (id) => {
    window.location.hash = id;
    setAba(id);
  };

  async function rodarTudo() {
    setRodandoTudo(true);
    const [scan, saude, seg] = await Promise.allSettled([
      api("/api/scan"), api("/api/saude"), api("/api/seguranca"),
    ]);
    setRes((r) => ({
      scan: scan.status === "fulfilled" ? scan.value : r.scan,
      saude: saude.status === "fulfilled" ? saude.value : r.saude,
      seg: seg.status === "fulfilled" ? seg.value : r.seg,
    }));
    setRodandoTudo(false);
  }

  // o olho do assistente olha para onde as coisas acontecem
  const eraRodando = useRef(false);
  useEffect(() => {
    if (eraRodando.current && !rodandoTudo) olharPara(".hero", 2200);
    eraRodando.current = rodandoTudo;
  }, [rodandoTudo]);
  useEffect(() => {
    if (alertas.nao_lidos > 0) olharPara(".badge", 2500);
  }, [alertas.nao_lidos]);

  const atual = ABAS.find(([id]) => id === aba);

  return (
    <div className="app">
      <aside className="side sem-imprimir">
        <Assistente cor={corDaNota(pontuacao(res))} rapido={rodandoTudo} />
        <nav className="nav">
          {ABAS.map(([id, nome, icone]) => (
            <button key={id} className={aba === id ? "ativa" : ""} onClick={() => ir(id)}>
              <Icone nome={icone} />
              {nome}
              {id === "inicio" && alertas.nao_lidos > 0 && <span className="badge">{alertas.nao_lidos}</span>}
            </button>
          ))}
        </nav>
        <div className="rodape-side">
          <button className="tema-toggle" onClick={alternarTema} title="Alternar tema claro/escuro">
            <span className="icone">
              {tema === "claro" ? (
                <svg viewBox="0 0 24 24"><path d="M12 3v1m0 16v1m9-9h1m-4 0h1m-6 3a1 1 0 100-2 1 1 0 000 2zm7-3a1 1 0 100-2 1 1 0 000 2zm-7 1a1 1 0 100-2 1 1 0 000 2zM2 4.27a4 4 0 011.41-5.83l1.42-1.42a1 1 0 011.42 0l1.42 1.42c.15.15.34.22.53.22s.38-.07.53-.22l1.42-1.42a1 1 0 011.42 0l1.42 1.42c.15.15.34.22.53.22s.38-.07.53-.22l1.42-1.42a1 1 0 011.42 0l1.42 1.42a4 4 0 01-5.66 5.65l-1.42-1.42a1 1 0 01-1.42 0l-1.42 1.42a1 1 0 01-1.42 0l-1.42-1.42a1 1 0 010-1.42zM18.73 19.27a4 4 0 01-1.41 5.83l-1.42-1.42a1 1 0 00-1.42 0l-1.42 1.42c-.15.15-.34.22-.53.22s-.38-.07-.53-.22l-1.42-1.42a1 1 0 00-1.42 0l-1.42 1.42a1 1 0 001.42 1.42l1.42-1.42c.15-.15.34-.22.53-.22s.38.07.53.22l1.42 1.42a1 1 0 001.42 0l1.42-1.42a4 4 0 015.66-5.65l1.42 1.42a1 1 0 001.42 0l1.42-1.42a1 1 0 000-1.42z" fill="currentColor"/></svg>
              ) : (
                <svg viewBox="0 0 24 24"><path d="M12 3c-4.97 0-9 4.03-9 9s4.03 9 9 9 9-4.03 9-9-4.03-9-9-9zm0 2c3.87 0 7 3.13 7 7s-3.13 7-7 7-7-3.13-7-7 3.13-7 7-7zm0-2a1 1 0 110 2 1 1 0 010-2zm-1 4a1 1 0 100 2 1 1 0 000-2zm11 4a1 1 0 100 2 1 1 0 000-2zm-7 7a1 1 0 100 2 1 1 0 000-2zm0-8a1 1 0 100 2 1 1 0 000-2zM5 9.5c0-.83.67-1.5 1.5-1.5s1.5.67 1.5 1.5-.67 1.5-1.5 1.5-1.5-.67-1.5-1.5zM19 15c0-.83.67-1.5 1.5-1.5s1.5.67 1.5 1.5-.67 1.5-1.5 1.5-1.5-.67-1.5-1.5z" fill="currentColor"/></svg>
              )}
            </span>
            {tema === "claro" ? "Claro" : "Escuro"}
          </button>
          {vivo.erro ? (
            <><span className="pulso off" />Servidor desconectado</>
          ) : (
            <><span className="pulso" />Monitor ativo</>
          )}
          {info && !info.admin && (
            <div className="limitado">
              Sem administrador: temperatura, desgaste dos discos e algumas conexões ficam indisponíveis.
            </div>
          )}
          <div className="versao">AmTech Cleaner {info?.versao ?? ""}{info?.compilacao ? ` · ${info.compilacao}` : ""}</div>
        </div>
      </aside>

      <main className="main">
        <div className="titulo-pag">
          <h1>{atual[1]}</h1>
          <p>{atual[3]}</p>
        </div>

        {vivo.erro && <div className="aviso">Sem conexão com o servidor. Confira se o server.py está rodando.</div>}

        {aba === "visao" && (
          <Visao vivo={vivo} res={res} alertas={alertas.alertas} naoLidos={alertas.nao_lidos}
                 marcarLidos={alertas.marcarLidos} rodarTudo={rodarTudo} rodandoTudo={rodandoTudo} ir={ir} />
        )}
        {aba === "seguranca" && <Seguranca res={res} setRes={setRes} />}
        {aba === "hardware" && <Hardware res={res} setRes={setRes} />}
        {aba === "rede" && <Rede vivo={vivo} />}
        {aba === "historico" && <Historico />}
        {aba === "limpeza" && <Limpeza />}
        {aba === "manutencao" && <Manutencao />}
        {aba === "relatorio" && <Relatorio res={res} rodarTudo={rodarTudo} rodandoTudo={rodandoTudo} />}
        {aba === "config" && <Config />}
      </main>
      <ModalHost />
      <Chat />
    </div>
  );
}
