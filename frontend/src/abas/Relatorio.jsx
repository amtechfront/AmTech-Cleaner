import { Botao, Card, COR, ROTULO, SecoesLista, statusScan } from "../ui.jsx";
import ListaAchados from "../achados.jsx";

export default function Relatorio({ res, rodarTudo, rodandoTudo }) {
  const resumo = [
    ["Ameaças", statusScan(res.scan)],
    ["Hardware", res.saude?.status],
    ["Segurança do Windows", res.seg?.status],
  ];

  return (
    <>
      <Card
        titulo="Relatório de verificação — AmTech Cleaner"
        acao={
          <span className="acoes sem-imprimir" style={{ marginTop: 0 }}>
            <Botao onClick={rodarTudo} ocupado={rodandoTudo} rotulo="Rodar tudo agora" rotuloOcupado="Rodando tudo..." />
            <button className="sec" onClick={() => window.print()}>Imprimir / salvar em PDF</button>
          </span>
        }
      >
        <p className="mut peq">
          Gerado em {new Date().toLocaleString("pt-BR")}. No diálogo de impressão, escolha "Salvar como PDF".
        </p>
        <div className="resumo">
          {resumo.map(([nome, st]) => (
            <div key={nome}>
              <span className="lbl">{nome}</span>{" "}
              <b style={{ color: st ? COR[st] : "var(--mut)" }}>{st ? ROTULO[st] : "não verificado"}</b>
            </div>
          ))}
        </div>
      </Card>

      <Card titulo="Ameaças"><ListaAchados scan={res.scan} interativo={false} /></Card>
      <Card titulo="Hardware"><SecoesLista dados={res.saude} /></Card>
      <Card titulo="Segurança do Windows"><SecoesLista dados={res.seg} /></Card>
    </>
  );
}
