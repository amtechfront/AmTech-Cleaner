import React from "react";
import { createRoot } from "react-dom/client";
import App from "./App.jsx";
import "./styles.css";

/** Se algo quebrar durante a montagem da tela, mostra o erro em vez de deixar a janela "morta". */
export class Falha extends React.Component {
  state = { erro: null };

  static getDerivedStateFromError(erro) {
    return { erro };
  }

  render() {
    if (!this.state.erro) return this.props.children;
    return (
      <div style={{ padding: 32, color: "#e6e9f0", font: "15px system-ui", maxWidth: 760 }}>
        <h2 style={{ marginTop: 0 }}>Algo deu errado ao montar a tela</h2>
        <p style={{ color: "#8793a8" }}>Tire um print desta mensagem e mande para quem mantém o programa.</p>
        <pre style={{ background: "#111827", border: "1px solid #1f2937", borderRadius: 10, padding: 14, whiteSpace: "pre-wrap", color: "#fca5a5" }}>
          {String(this.state.erro?.stack || this.state.erro).slice(0, 1500)}
        </pre>
        <button onClick={() => window.location.reload()}>Recarregar</button>
      </div>
    );
  }
}

/** Erros fora do React (eventos, promessas) aparecem num aviso discreto no canto da tela. */
function avisarErro(msg) {
  let el = document.getElementById("aviso-erro");
  if (!el) {
    el = document.createElement("div");
    el.id = "aviso-erro";
    el.style.cssText = "position:fixed;right:16px;bottom:16px;z-index:200;max-width:420px;padding:10px 14px;border-radius:10px;" +
      "background:#3b1d1d;border:1px solid #f87171;color:#fecaca;font:13px system-ui;cursor:pointer";
    el.title = "Clique para fechar";
    el.onclick = () => el.remove();
    document.body.appendChild(el);
  }
  el.textContent = "Erro: " + String(msg).slice(0, 200);
}
window.addEventListener("error", (e) => avisarErro(e.message));
window.addEventListener("unhandledrejection", (e) => avisarErro(e.reason?.message || e.reason));

createRoot(document.getElementById("root")).render(
  <Falha>
    <App />
  </Falha>,
);
