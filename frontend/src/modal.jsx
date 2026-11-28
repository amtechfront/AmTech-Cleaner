import { useCallback, useEffect, useRef, useState } from "react";
import Avatar from "./Avatar.jsx";

let abrir = null;

/**
 * Pergunta ao usuario antes de uma acao. Devolve uma Promise<boolean>.
 * opcoes: { titulo, texto, detalhe, itens: [{rotulo, texto}], confirmar, cancelar, variante }
 * variante: "normal" | "atencao" | "perigo"
 */
export function confirmar(opcoes) {
  return new Promise((resolver) => {
    if (!abrir) {
      // sem a janela montada (nao deve acontecer): cai no padrao do navegador
      resolver(window.confirm([opcoes.titulo, opcoes.texto].filter(Boolean).join("\n\n")));
      return;
    }
    abrir({ ...opcoes, resolver });
  });
}

const COR_OLHO = { normal: "#22d3ee", atencao: "#fbbf24", perigo: "#f87171" };

function Modal({ item, onFechar }) {
  const { titulo, texto, detalhe, itens, variante = "normal" } = item;
  const rotuloOk = item.confirmar || "Confirmar";
  const rotuloNao = item.cancelar || "Cancelar";
  const ok = useRef(null);
  const nao = useRef(null);

  useEffect(() => {
    const anterior = document.activeElement;
    // em acoes perigosas, o Enter nao confirma sem querer
    (variante === "perigo" ? nao : ok).current?.focus();
    const tecla = (e) => {
      if (e.key === "Escape") {
        e.preventDefault();
        onFechar(false);
      } else if (e.key === "Tab") {
        e.preventDefault();
        const ordem = [nao.current, ok.current];
        const i = ordem.indexOf(document.activeElement);
        ordem[(i + (e.shiftKey ? -1 : 1) + 2) % 2].focus();
      }
    };
    document.addEventListener("keydown", tecla, true);
    return () => {
      document.removeEventListener("keydown", tecla, true);
      anterior?.focus?.();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div className="modal-fundo" onMouseDown={(e) => e.target === e.currentTarget && onFechar(false)}>
      <div className={`modal ${variante}`} role="dialog" aria-modal="true" aria-labelledby="modal-titulo">
        <div className="modal-cab">
          <Avatar tamanho={54} cor={COR_OLHO[variante] || COR_OLHO.normal} />
          <div>
            <div className="modal-t" id="modal-titulo">{titulo}</div>
            {detalhe && <div className="modal-d">{detalhe}</div>}
          </div>
        </div>
        {texto && <p className="modal-x">{texto}</p>}
        {itens?.length > 0 && (
          <ul className="modal-itens">
            {itens.map((i, n) => (
              <li key={n}><b>{i.rotulo}</b>{i.texto}</li>
            ))}
          </ul>
        )}
        <div className="modal-acoes">
          <button ref={nao} className="sec" onClick={() => onFechar(false)}
                  data-ajuda="Fecha esta janela sem fazer nada." data-ajuda-titulo={rotuloNao}>
            {rotuloNao}
          </button>
          <button ref={ok} className={variante === "perigo" ? "perigo-solido" : ""} onClick={() => onFechar(true)}
                  data-ajuda="Segue com a ação descrita nesta janela." data-ajuda-titulo={rotuloOk}>
            {rotuloOk}
          </button>
        </div>
      </div>
    </div>
  );
}

/** Montar uma vez no App. Mostra as perguntas em fila. */
export function ModalHost() {
  const [fila, setFila] = useState([]);
  const atual = useRef(null);
  atual.current = fila[0] || null;

  useEffect(() => {
    abrir = (item) => setFila((f) => [...f, item]);
    return () => {
      abrir = null;
    };
  }, []);

  const fechar = useCallback((valor) => {
    atual.current?.resolver(valor);
    setFila((f) => f.slice(1));
  }, []);

  return fila.length ? <Modal key={fila[0].resolver.toString() + fila.length} item={fila[0]} onFechar={fechar} /> : null;
}
