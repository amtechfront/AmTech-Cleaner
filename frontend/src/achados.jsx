import { useState } from "react";
import { post } from "./api.js";
import { confirmar } from "./modal.jsx";
import { Tag } from "./ui.jsx";

export default function ListaAchados({ scan, interativo = true, onMudou }) {
  const [msgs, setMsgs] = useState({});
  const [vt, setVt] = useState({});

  if (!scan) return <p className="mut">Nenhuma varredura feita ainda.</p>;

  const n = { ALTO: 0, MEDIO: 0, BAIXO: 0 };
  scan.achados.forEach((a) => n[a.nivel]++);

  async function acao(a, tipo, confirma) {
    if (confirma && !(await confirmar(confirma))) return;
    try {
      const r = await post("/api/acao", { chave: a.chave, tipo });
      setMsgs((m) => ({ ...m, [a.chave]: r.msg }));
      onMudou?.();
    } catch (e) {
      setMsgs((m) => ({ ...m, [a.chave]: "Erro: " + e.message }));
    }
  }

  async function consultarVt(a) {
    setVt((v) => ({ ...v, [a.chave]: { carregando: true } }));
    try {
      const r = await post("/api/vt", { chave: a.chave });
      setVt((v) => ({ ...v, [a.chave]: r }));
    } catch (e) {
      setVt((v) => ({ ...v, [a.chave]: { erro: e.message } }));
    }
  }

  function resultadoVt(r) {
    if (!r) return null;
    if (r.carregando) return <div className="dica">Consultando o VirusTotal...</div>;
    if (r.erro) return <div className="dica" style={{ color: "var(--bad)" }}>{r.erro}</div>;
    if (!r.encontrado) {
      return (
        <div className="dica">
          O VirusTotal não conhece este arquivo (comum em programas novos ou pouco usados).{" "}
          <a href={r.link} target="_blank" rel="noreferrer">Abrir</a>
        </div>
      );
    }
    const total = r.malicioso + r.suspeito + r.limpo;
    const ruim = r.malicioso > 0;
    return (
      <div className="dica" style={{ color: ruim ? "var(--bad)" : "var(--ok)" }}>
        {r.malicioso} de {total} antivírus marcam como malicioso ({r.suspeito} suspeito).{" "}
        <a href={r.link} target="_blank" rel="noreferrer">Ver detalhes</a>
      </div>
    );
  }

  return (
    <>
      <div className="mut peq" style={{ marginBottom: 8 }}>
        {scan.hora}. {n.ALTO} alto, {n.MEDIO} médio, {n.BAIXO} baixo.{" "}
        {scan.ignorados} processos conhecidos e {scan.assinados} programas com assinatura válida foram dispensados.
      </div>
      {scan.achados.length === 0 ? (
        <p style={{ color: "var(--ok)" }}>Nenhum indício encontrado.</p>
      ) : (
        <div className="scroll">
          <table>
            <thead>
              <tr><th style={{ width: 80 }}>Nível</th><th>Detalhe</th></tr>
            </thead>
            <tbody>
              {scan.achados.map((a) => {
                const processo = a.pid && (a.tipo === "processo" || a.tipo === "rede");
                return (
                  <tr key={a.chave}>
                    <td><Tag classe={a.nivel}>{a.nivel}</Tag></td>
                    <td>
                      {a.texto}
                      {a.assinatura && <div className="dica">Assinatura: {a.assinatura}</div>}
                      {interativo && (
                        <div className="acoes">
                          {a.exe && <button className="sec" onClick={() => acao(a, "abrir_pasta")}>Abrir pasta</button>}
                          {a.exe && <button className="sec" onClick={() => consultarVt(a)}>VirusTotal</button>}
                          {a.exe && <button className="sec" onClick={() => acao(a, "ignorar", { titulo: "Ignorar este arquivo?", texto: `${a.nome || "Este arquivo"} deixa de gerar alertas nas próximas varreduras.`, detalhe: a.exe, confirmar: "Ignorar" })}>Ignorar</button>}
                          {a.exe && (a.nivel === "ALTO" || a.nivel === "MEDIO") && (
                            <button className="perigo" onClick={() => acao(a, "quarentena", { titulo: "Mandar para a quarentena?", texto: "O processo é encerrado e o arquivo fica guardado numa pasta isolada, sem ser apagado. Dá para restaurar depois, aqui mesmo na aba Segurança.", detalhe: a.exe, confirmar: "Mandar para a quarentena", variante: "perigo" })}>Quarentena</button>
                          )}
                          {processo && <button className="perigo" onClick={() => acao(a, "encerrar", { titulo: "Encerrar o processo?", texto: `${a.nome} será fechado agora. Trabalho não salvo nele é perdido.`, detalhe: a.exe, confirmar: "Encerrar", variante: "perigo" })}>Encerrar</button>}
                          {a.tipo === "inicio" && <button className="perigo" onClick={() => acao(a, "desativar_inicio", { titulo: "Tirar da inicialização?", texto: `${a.valor} deixa de abrir junto com o Windows. O comando anterior aparece na resposta, caso você queira recriar depois.`, confirmar: "Desativar", variante: "atencao" })}>Desativar na inicialização</button>}
                        </div>
                      )}
                      {msgs[a.chave] && <div className="dica">{msgs[a.chave]}</div>}
                      {resultadoVt(vt[a.chave])}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}
