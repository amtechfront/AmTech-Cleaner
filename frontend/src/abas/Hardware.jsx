import { useState } from "react";
import { api } from "../api.js";
import { Botao, Card, SecoesLista } from "../ui.jsx";
import { AvisoCorrecao, itensCorrigiveis, useCorrecoes } from "../correcoes.jsx";

export default function Hardware({ res, setRes }) {
  const [checando, setChecando] = useState(false);
  const [erro, setErro] = useState("");

  async function verificar() {
    setChecando(true);
    setErro("");
    try {
      const saude = await api("/api/saude");
      setRes((r) => ({ ...r, saude }));
    } catch (e) {
      setErro("Erro ao verificar: " + e.message);
    }
    setChecando(false);
  }

  const corr = useCorrecoes(verificar);
  const lote = itensCorrigiveis(res.saude, true);

  return (
    <Card
      titulo="Saúde do hardware"
      acao={
        <span className="acoes" style={{ marginTop: 0 }}>
          {lote.length > 0 && (
            <button disabled={corr.ocupado} onClick={() => corr.aplicarLote(lote)}>
              Corrigir o que for possível ({lote.length})
            </button>
          )}
          <Botao onClick={verificar} ocupado={checando} rotulo="Verificar hardware" rotuloOcupado="Verificando..." />
        </span>
      }
    >
      {erro && <p style={{ color: "var(--bad)" }}>{erro}</p>}
      <AvisoCorrecao aviso={corr.aviso} desfazer={corr.desfazer} ocupado={corr.ocupado} />
      <SecoesLista dados={res.saude} corrigir={corr.aplicar} ocupado={corr.ocupado} />
    </Card>
  );
}
