import { useCallback, useEffect, useRef, useState } from "react";
import { api, obterSessionToken, obterCsrfToken } from "./api.js";

/**
 * Chatbot interno do AmTech Cleaner.
 * Responde perguntas de usabilidade baseadas na documentacao do app.
 * Abre em um painel lateral (ou flutuante em telas estreitas).
 */
export default function Chat() {
  const [aberta, setAberta] = useState(false);
  const [digitando, setDigitando] = useState("");
  const [mensagens, setMensagens] = useState([]);
  const [enviando, setEnviando] = useState(false);
  const [tokensProntos, setTokensProntos] = useState(false);
  const fim = useRef(null);

  useEffect(() => {
    if (fim.current) fim.current.scrollTop = fim.current.scrollHeight;
  }, [mensagens]);

  const adicionar = useCallback((texto, quem) => {
    setMensagens((antes) => [...antes, { texto, quem, ts: Date.now() }]);
  }, []);

  const inicializarTokens = useCallback(async () => {
    try {
      await obterSessionToken();
      await obterCsrfToken();
      setTokensProntos(true);
    } catch {
      setTokensProntos(true); // ainda tenta enviar; o backend vai avisar se falhar
    }
  }, []);

  useEffect(() => {
    inicializarTokens();
    adicionar(
      "Oi! Sou o assistente do AmTech Cleaner. Pergunte qualquer coisa sobre como usar o app: limpeza, varredura, segurança, manutenção, configurações e mais.",
      "bot"
    );
  }, [inicializarTokens, adicionar]);

  const enviar = useCallback(async () => {
    const p = (digitando || "").trim();
    if (!p) return;
    setDigitando("");
    adicionar(p, "usuario");
    setEnviando(true);
    try {
      const r = await api("/api/chat", {
        method: "POST",
        body: JSON.stringify({ pergunta: p }),
      });
      if (r.ok) {
        adicionar(r.resposta || "Sem resposta.", "bot");
      } else {
        adicionar("Não consegui responder agora. Tente novamente em instantes.", "bot");
      }
    } catch (e) {
      adicionar("Erro: " + (e.message || "falha ao consultar o chat."), "bot");
    } finally {
      setEnviando(false);
    }
  }, [digitando]);

  return (
    <>
      {/* botao flutuante para abrir o chat */}
      <button
        className="chat-flutuante"
        onClick={() => setAberta((a) => !a)}
        aria-label={aberta ? "Fechar chat" : "Abrir chat do assistente"}
        title={aberta ? "Fechar chat" : "Abrir chat do assistente"}
      >
        {aberta ? "✕" : "💬"}
      </button>

      {/* painel do chat */}
      {aberta && (
        <div className="chat-painel">
          <div className="chat-cabeca">
            <span className="chat-titulo">Assistente AmTech Cleaner</span>
            <button className="chat-fechar" onClick={() => setAberta(false)}>✕</button>
          </div>
          <div className="chat-corpo" ref={fim}>
            {mensagens.map((m, i) => (
              <div
                key={i}
                className={`chat-msg ${m.quem === "usuario" ? "chat-usuario" : "chat-bot"}`}
              >
                <span className="chat-autor">
                  {m.quem === "usuario" ? "Você" : "Assistente"}
                </span>
                <span className="chat-texto">{m.texto}</span>
              </div>
            ))}
            {enviando && (
              <div className="chat-msg chat-bot">
                <span className="chat-autor">Assistente</span>
                <span className="chat-texto">digitando…</span>
              </div>
            )}
          </div>
          <div className="chat-rodape">
            <input
              className="chat-input"
              placeholder="Pergunte sobre o app (ex: como limpar temporários)"
              value={digitando}
              onChange={(e) => setDigitando(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && enviar()}
              disabled={!tokensProntos}
            />
            <button className="chat-enviar" onClick={enviar} disabled={!tokensProntos || enviando || !digitando.trim()}>
              Enviar
            </button>
          </div>
        </div>
      )}
    </>
  );
}
