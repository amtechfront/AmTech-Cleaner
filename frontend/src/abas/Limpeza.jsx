import { useState } from "react";
import { api, post } from "../api.js";
import { confirmar } from "../modal.jsx";
import { Botao, Card, fmtBytes } from "../ui.jsx";

export default function Limpeza() {
  const [d, setD] = useState(null);
  const [calc, setCalc] = useState(false);
  const [limpando, setLimpando] = useState(false);
  const [resultado, setResultado] = useState(null);
  const [pastas, setPastas] = useState(null);
  const [lendo, setLendo] = useState(false);
  const [erro, setErro] = useState("");

  async function calcular() {
    setCalc(true);
    setResultado(null);
    setErro("");
    try {
      setD(await api("/api/limpeza"));
    } catch (e) {
      setErro(e.message);
    }
    setCalc(false);
  }

  async function limpar() {
    const ok = await confirmar({
      titulo: "Limpar os temporários?",
      texto: `Vão ser apagados ${fmtBytes(d.removivel)} de arquivos temporários com mais de 1 dia. Arquivos em uso são pulados.`,
      confirmar: "Limpar agora",
    });
    if (!ok) return;
    setLimpando(true);
    try {
      setResultado(await post("/api/limpeza/executar"));
      setD(await api("/api/limpeza"));
    } catch (e) {
      setErro(e.message);
    }
    setLimpando(false);
  }

  async function lerPastas() {
    setLendo(true);
    try {
      setPastas(await api("/api/limpeza/pastas"));
    } catch (e) {
      setErro(e.message);
    }
    setLendo(false);
  }

  return (
    <>
      <Card
        titulo="Arquivos temporários"
        acao={<Botao onClick={calcular} ocupado={calc} rotulo="Calcular" rotuloOcupado="Calculando..." />}
      >
        {erro && <p style={{ color: "var(--bad)" }}>{erro}</p>}
        {!d ? (
          <p className="mut">Clique em Calcular para ver quanto dá para liberar. Só arquivos com mais de 1 dia entram na limpeza.</p>
        ) : (
          <>
            <div className="scroll">
              <table>
                <thead><tr><th>Local</th><th>Total</th><th>Dá para limpar</th></tr></thead>
                <tbody>
                  {d.locais.map((l) => (
                    <tr key={l.caminho}>
                      <td>{l.nome}<div className="dica">{l.caminho}</div></td>
                      <td>{fmtBytes(l.total)}</td>
                      <td>{fmtBytes(l.removivel)} ({l.arquivos} arquivos)</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="row" style={{ marginTop: 12 }}>
              <div><b>{fmtBytes(d.removivel)}</b> podem ser liberados.</div>
              <Botao onClick={limpar} ocupado={limpando} disabled={!d.removivel} rotulo="Limpar agora" rotuloOcupado="Limpando..." />
            </div>
            {resultado && (
              <p style={{ color: "var(--ok)" }}>
                Liberados {fmtBytes(resultado.liberado)} ({resultado.apagados} arquivos apagados
                {resultado.falhas ? `, ${resultado.falhas} em uso foram pulados` : ""}).
              </p>
            )}
          </>
        )}
      </Card>

      <Card
        titulo="Pastas maiores do seu perfil"
        acao={<Botao onClick={lerPastas} ocupado={lendo} rotulo="Analisar" rotuloOcupado="Analisando..." />}
      >
        {!pastas ? (
          <p className="mut">Mostra as 10 pastas que mais ocupam espaço dentro do seu usuário. Pode levar até 40 segundos.</p>
        ) : (
          <>
            <div className="scroll">
              <table>
                <thead><tr><th>Pasta</th><th>Tamanho</th></tr></thead>
                <tbody>
                  {pastas.pastas.map((p) => (
                    <tr key={p.caminho}><td>{p.nome}<div className="dica">{p.caminho}</div></td><td>{fmtBytes(p.tamanho)}</td></tr>
                  ))}
                </tbody>
              </table>
            </div>
            {pastas.parcial && <p className="mut peq">A análise parou no limite de tempo, então os números podem estar incompletos.</p>}
          </>
        )}
      </Card>
    </>
  );
}
