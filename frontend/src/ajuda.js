const norm = (s) =>
  String(s || "")
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/\(\d+\)/g, "")
    .replace(/[↓↑·]/g, " ")
    .replace(/\d+\s*$/g, "")
    .replace(/\s+/g, " ")
    .trim();

const BOTOES = {
  // menu
  inicio: "Painel em órbita: o assistente no centro e todos os módulos ao redor. Passe o mouse num módulo para ver a ligação.",
  "visao geral": "Resumo do seu PC: nota de saúde, uso de CPU, memória e rede, e os alertas recentes.",
  seguranca: "Procura mineradores e programas suspeitos, confere as proteções do Windows e deixa você corrigir o que for preciso.",
  hardware: "Mostra a saúde dos discos e da memória, as temperaturas e os erros do sistema dos últimos 7 dias.",
  rede: "Mostra quem está usando a internet, a velocidade e as portas abertas para fora.",
  historico: "Gráficos de como CPU, memória, temperatura e desgaste dos discos mudaram ao longo do tempo.",
  limpeza: "Apaga arquivos temporários e mostra quais pastas ocupam mais espaço.",
  manutencao: "Reparos do Windows sem abrir o terminal: DNS, SFC, DISM, winget, MRT e outros.",
  relatorio: "Reúne tudo numa página para imprimir ou salvar em PDF.",
  configuracoes: "Varredura automática, notificações, chave do VirusTotal e lista de exceções.",
  // botoes
  "verificacao completa": "Roda de uma vez a varredura de ameaças, a saúde do hardware e a segurança do Windows, e calcula a nota.",
  "ver detalhes": "Abre a aba com os detalhes dessa verificação.",
  "varrer agora": "Procura mineradores e programas suspeitos nos processos, na rede e na inicialização do Windows.",
  verificar: "Confere o antivírus, o firewall e as configurações de segurança do Windows.",
  "verificar hardware": "Confere discos, memória, temperaturas e erros do sistema.",
  "corrigir tudo que e seguro": "Aplica de uma vez as correções de baixo risco. Antes de agir, mostra a lista e pede a sua confirmação.",
  "corrigir o que for possivel": "Aplica de uma vez as correções possíveis. Antes de agir, mostra a lista e pede a sua confirmação.",
  "marcar como lidos": "Tira o aviso de alertas novos.",
  atualizar: "Lê as conexões de rede de novo, agora.",
  calcular: "Mede quanto espaço os temporários ocupam, sem apagar nada.",
  "limpar agora": "Apaga os temporários com mais de 1 dia. Arquivos em uso são pulados.",
  analisar: "Lista as 10 pastas que mais ocupam espaço no seu usuário. Pode levar até 40 segundos.",
  "rodar tudo agora": "Executa as três verificações e atualiza o relatório.",
  "imprimir / salvar em pdf": "Abre a impressão. Escolha “Salvar como PDF” para gerar o arquivo.",
  "abrir pasta": "Abre o Explorer no lugar onde o arquivo está.",
  virustotal: "Consulta o arquivo no VirusTotal e mostra quantos antivírus o marcam como perigoso. Precisa da chave nas Configurações.",
  ignorar: "Coloca este arquivo nas exceções, e ele deixa de gerar alerta.",
  encerrar: "Fecha o processo na hora. Trabalho não salvo nele é perdido.",
  "encerrar o amtech cleaner": "Fecha o programa por completo, inclusive o monitor em segundo plano.",
  quarentena: "Encerra o processo e guarda o arquivo numa pasta isolada, sem apagar. Dá para restaurar depois.",
  "desativar na inicializacao": "Tira o programa da lista que abre junto com o Windows.",
  restaurar: "Devolve o arquivo ao lugar de onde ele saiu.",
  excluir: "Apaga o arquivo de vez. Não dá para desfazer.",
  desfazer: "Desfaz a última correção aplicada.",
  cancelar: "Interrompe a tarefa que está rodando.",
  "fechar resultado": "Esconde o painel de resultado desta tarefa.",
  "reiniciar agora": "Reinicia o PC em 60 segundos. Dá para cancelar logo depois.",
  "salvar chave": "Guarda a chave do VirusTotal neste computador.",
  remover: "Tira este item da lista.",
  adicionar: "Coloca o caminho digitado na lista de exceções.",
  ativar: "Pede ao navegador permissão para mostrar avisos.",
};

// textos que comecam com...
const PREFIXOS = [
  ["varrer sozinho", "Liga a varredura automática em segundo plano, enquanto o programa estiver aberto."],
  ["a cada", "De quanto em quanto tempo a varredura automática roda."],
  ["avisar com notificacao", "Mostra um aviso do Windows quando a varredura achar algo sério."],
  ["alertar processo com cpu", "Acima deste uso de um núcleo, um processo vira alerta. Quanto menor o número, mais sensível."],
  ["nao alertar programas com assinatura", "Programas com assinatura digital válida em pastas incomuns deixam de alertar."],
  ["modo ajuda", "Liga ou desliga o modo ajuda. Ligado, eu explico qualquer botão quando você passa o mouse."],
];

const TILES = {
  cpu: "Quanto do processador está em uso agora.",
  memoria: "Quanto da memória RAM está em uso agora.",
  rede: "Velocidade de download (↓) e upload (↑) neste momento.",
  "portas de mineracao": "Conexões abertas em portas que pools de mineração usam. O normal é zero.",
  ameacas: "Resultado da última varredura de ameaças.",
  hardware: "Resultado da última verificação de hardware.",
  "seguranca do windows": "Resultado da última verificação das proteções do Windows.",
};

const TAGS = {
  alto: "Quase certeza de problema, como um minerador conhecido. Vale agir.",
  medio: "Merece uma olhada, mas pode ser algo legítimo.",
  baixo: "Informação. Normalmente sem risco.",
  ok: "Está tudo certo neste item.",
  atencao: "Vale revisar este item.",
  critico: "Problema sério. Recomendo corrigir.",
  "reinicia o pc": "Depois de rodar, é preciso reiniciar o PC.",
  "risco medio": "Mexe em configurações do sistema. Leia a confirmação antes de seguir.",
  "nao verificado": "Ainda não rodou esta verificação.",
};

const CARDS = {
  "varredura de ameacas": "Procura mineradores e programas suspeitos. Em cada achado você pode abrir a pasta, consultar o VirusTotal, ignorar, encerrar ou mandar para a quarentena.",
  quarentena: "Arquivos isolados por segurança. Dá para restaurar ou excluir de vez.",
  "seguranca do windows": "Confere antivírus, firewall e configurações. Itens com problema têm botão para corrigir.",
  "saude do hardware": "Estado de discos, memória e temperaturas, mais erros do sistema dos últimos 7 dias.",
  "alertas recentes": "Avisos gerados pelas varreduras e pelo monitor de CPU.",
  "processos que mais usam cpu agora": "Os programas que mais pesam no processador neste momento.",
  "cpu": "Gráfico do uso do processador nos últimos 2 minutos.",
  "arquivos temporarios": "Sobras de programas e do Windows que podem ser apagadas sem risco.",
  "pastas maiores do seu perfil": "Mostra o que está ocupando mais espaço no seu usuário.",
  conexoes: "Quem está conectado à internet agora. Portas de mineração aparecem primeiro.",
  "velocidade": "Download e upload dos últimos 2 minutos.",
  periodo: "Escolha de quanto tempo para trás os gráficos mostram.",
  "temperatura e desgaste ao longo do tempo": "Escolha uma medição para ver como ela mudou. As medições são salvas a cada verificação de hardware.",
  "ultimas varreduras de ameacas": "Histórico de quantos achados cada varredura teve.",
  "varredura automatica": "Faz o programa varrer sozinho de tempos em tempos e avisar se achar algo.",
  sensibilidade: "Ajusta o quanto o programa desconfia de processos pesados.",
  virustotal: "Serviço que pergunta a dezenas de antivírus sobre um arquivo. Precisa de uma chave gratuita.",
  "excecoes (caminhos ignorados na varredura)": "Lista de caminhos que nunca geram alerta de pasta ou CPU. Mineradores conhecidos nunca são ignorados.",
  aplicativo: "Controles do próprio programa.",
  "relatorio completo": "Resumo para imprimir ou salvar em PDF.",
  "relatorio de verificacao — amtech cleaner": "Resumo para imprimir ou salvar em PDF.",
};

const rotulo = (el) => String(el.dataset?.ajudaTitulo || el.textContent || "").replace(/\s+/g, " ").replace(/\(\d+\)/g, "").trim().slice(0, 48);

function buscarBotao(chave) {
  if (!chave) return null;
  if (BOTOES[chave]) return BOTOES[chave];
  const p = PREFIXOS.find(([k]) => chave.startsWith(k));
  return p ? p[1] : null;
}

/** Descobre o que explicar para o elemento sob o mouse. Devolve {el, titulo, texto} ou null. */
export function resolver(origem) {
  if (!origem || typeof origem.closest !== "function") return null;
  if (origem.closest("[data-sem-ajuda]")) return null;

  const manual = origem.closest("[data-ajuda]");
  if (manual) return { el: manual, titulo: rotulo(manual), texto: manual.dataset.ajuda };

  const controle = origem.closest("button, label, select, input, a");
  if (controle) {
    const texto = buscarBotao(norm(controle.textContent || controle.getAttribute("aria-label") || controle.placeholder));
    if (texto) return { el: controle, titulo: rotulo(controle), texto };
  }

  const tag = origem.closest(".tag");
  if (tag && TAGS[norm(tag.textContent)]) return { el: tag, titulo: rotulo(tag), texto: TAGS[norm(tag.textContent)] };

  const tile = origem.closest(".tile");
  if (tile) {
    const t = TILES[norm(tile.querySelector(".lbl")?.textContent)];
    if (t) return { el: tile, titulo: rotulo(tile.querySelector(".lbl")), texto: t };
  }

  const card = origem.closest(".card");
  const titulo = card?.querySelector(".card-t");
  if (titulo) {
    const chave = norm(titulo.textContent);
    const t = CARDS[chave] || Object.entries(CARDS).find(([k]) => chave.startsWith(k))?.[1];
    if (t) return { el: card, titulo: rotulo(titulo), texto: t };
  }
  return null;
}

export { norm };
