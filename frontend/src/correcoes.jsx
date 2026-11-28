import { useState } from "react";
import { post } from "./api.js";
import { confirmar } from "./modal.jsx";

/** Lista as correcoes distintas presentes nos itens de uma verificacao. */
export function itensCorrigiveis(dados, apenasLote = false) {
  if (!dados) return [];
  const vistos = new Map();
  for (const s of dados.secoes) {
    for (const it of s.itens) {
      const c = it.correcao;
      if (c && (!apenasLote || c.lote) && !vistos.has(c.id)) vistos.set(c.id, c);
    }
  }
  return [...vistos.values()];
}

async function executar(id, desfazer = false) {
  try {
    const r = await post("/api/corrigir", { id, desfazer });
    return { ok: true, msg: r.msg, desfazer: r.desfazer ? id : null };
  } catch (e) {
    return { ok: false, msg: e.message };
  }
}

export function useCorrecoes(atualizar) {
  const [ocupado, setOcupado] = useState(false);
  const [aviso, setAviso] = useState(null);

  async function terminar(resultado) {
    setAviso(resultado);
    await atualizar();
    setOcupado(false);
  }

  async function aplicar(c) {
    if (!(await confirmar({ titulo: `${c.rotulo}?`, texto: c.confirmar, confirmar: c.rotulo, variante: c.lote ? "normal" : "atencao" }))) return;
    setOcupado(true);
    setAviso(null);
    await terminar(await executar(c.id));
  }

  async function desfazer(id) {
    setOcupado(true);
    await terminar(await executar(id, true));
  }

  async function aplicarLote(lista) {
    const ok = await confirmar({
      titulo: `Aplicar ${lista.length} correções?`,
      texto: "Elas são aplicadas uma depois da outra. Se alguma falhar, o app avisa qual.",
      itens: lista.map((c) => ({ rotulo: c.rotulo, texto: c.confirmar })),
      confirmar: "Aplicar tudo",
    });
    if (!ok) return;
    setOcupado(true);
    setAviso(null);
    const feitas = [];
    for (const c of lista) feitas.push({ c, r: await executar(c.id) });
    const falhas = feitas.filter((x) => !x.r.ok);
    await terminar({
      ok: falhas.length === 0,
      msg:
        `${feitas.length - falhas.length} de ${feitas.length} correções aplicadas.` +
        (falhas.length ? " Não deu para: " + falhas.map((f) => `${f.c.rotulo} (${f.r.msg})`).join("; ") : ""),
    });
  }

  return { ocupado, aviso, aplicar, desfazer, aplicarLote };
}

export function AvisoCorrecao({ aviso, desfazer, ocupado }) {
  if (!aviso) return null;
  return (
    <div className={aviso.ok ? "aviso-ok" : "aviso"}>
      {aviso.msg}
      {aviso.desfazer && (
        <button className="sec" style={{ marginLeft: 12 }} disabled={ocupado} onClick={() => desfazer(aviso.desfazer)}>
          Desfazer
        </button>
      )}
    </div>
  );
}
