import { useCallback, useEffect, useState } from "react";
import { api, post } from "../api.js";
import { confirmar } from "../modal.jsx";
import { Card, fmtData } from "../ui.jsx";

export default function Quarentena({ versao }) {
  const [lista, setLista] = useState([]);
  const [msg, setMsg] = useState("");

  const carregar = useCallback(() => {
    api("/api/quarentena").then(setLista).catch(() => {});
  }, []);

  useEffect(() => {
    carregar();
  }, [carregar, versao]);

  async function agir(acao, item, confirma) {
    if (confirma && !(await confirmar(confirma))) return;
    try {
      const r = await post(`/api/quarentena/${acao}`, { id: item.id });
      setMsg(r.msg);
    } catch (e) {
      setMsg("Erro: " + e.message);
    }
    carregar();
  }

  return (
    <Card titulo="Quarentena">
      {msg && <p className="mut peq">{msg}</p>}
      {lista.length === 0 ? (
        <p className="mut">Nenhum arquivo em quarentena. Arquivos isolados nos achados aparecem aqui e podem ser restaurados.</p>
      ) : (
        <div className="scroll">
          <table>
            <thead><tr><th>Arquivo</th><th>Quando</th><th></th></tr></thead>
            <tbody>
              {lista.map((i) => (
                <tr key={i.id}>
                  <td>{i.nome}<div className="dica">{i.original}</div></td>
                  <td className="mut peq">{fmtData(i.ts)}</td>
                  <td>
                    <div className="acoes" style={{ marginTop: 0 }}>
                      <button className="sec" disabled={!i.existe} onClick={() => agir("restaurar", i)}>Restaurar</button>
                      <button className="perigo" onClick={() => agir("excluir", i, { titulo: "Excluir de vez?", texto: `${i.nome} é apagado definitivamente. Não dá para desfazer.`, detalhe: i.original, confirmar: "Excluir", variante: "perigo" })}>Excluir</button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  );
}
