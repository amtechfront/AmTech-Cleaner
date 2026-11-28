import { useState } from "react";
import { api } from "../api.js";
import { Botao, Card, SecoesLista } from "../ui.jsx";
import ListaAchados from "../achados.jsx";
import Quarentena from "./Quarentena.jsx";
import { AvisoCorrecao, itensCorrigiveis, useCorrecoes } from "../correcoes.jsx";

export default function Seguranca({ res, setRes }) {
  const [varrendo, setVarrendo] = useState(false);
  const [checando, setChecando] = useState(false);
  const [erro, setErro] = useState("");
  const [versaoQ, setVersaoQ] = useState(0);

  async function varrer() {
    setVarrendo(true);
    setErro("");
    try {
      setRes((r) => ({ ...r, scan: null }));
      const scan = await api("/api/scan");
      setRes((r) => ({ ...r, scan }));
    } catch (e) {
      setErro("Erro ao varrer: " + e.message);
    }
    setVarrendo(false);
  }

  async function checarSeg() {
    setChecando(true);
    try {
      const seg = await api("/api/seguranca");
      setRes((r) => ({ ...r, seg }));
    } catch (e) {
      setErro("Erro na verificação: " + e.message);
    }
    setChecando(false);
  }

  const corr = useCorrecoes(checarSeg);
  const lote = itensCorrigiveis(res.seg, true);

  return (
    <>
      <Card
        titulo="Varredura de ameaças"
        acao={<Botao onClick={varrer} ocupado={varrendo} rotulo="Varrer agora" rotuloOcupado="Varrendo..." />}
      >
        {erro && <p style={{ color: "var(--bad)" }}>{erro}</p>}
        <ListaAchados scan={res.scan} onMudou={() => setVersaoQ((v) => v + 1)} />
      </Card>

      <Quarentena versao={versaoQ} />

      <Card
        titulo="Segurança do Windows"
        acao={
          <span className="acoes" style={{ marginTop: 0 }}>
            {lote.length > 0 && (
              <button disabled={corr.ocupado} onClick={() => corr.aplicarLote(lote)}>
                Corrigir tudo que é seguro ({lote.length})
              </button>
            )}
            <Botao onClick={checarSeg} ocupado={checando} rotulo="Verificar" rotuloOcupado="Verificando..." />
          </span>
        }
      >
        <AvisoCorrecao aviso={corr.aviso} desfazer={corr.desfazer} ocupado={corr.ocupado} />
        <SecoesLista dados={res.seg} corrigir={corr.aplicar} ocupado={corr.ocupado} />
      </Card>
    </>
  );
}
