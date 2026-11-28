# AmTech Cleaner - Perguntas e Respostas de Uso

Este arquivo contém apenas respostas de usabilidade para o chatbot do app.
Não inclui detalhes internos de segurança, endpoints da API ou arquitetura.

---

## Como iniciar o app

**Como faço para abrir o AmTech Cleaner?**
Rode `py server.py` ou use o script `scripts\iniciar.bat`. O painel abre em `http://127.0.0.1:5050`. Se tiver o executável, rode o `AmTechCleaner.exe` como administrador.

**Preciso de administrador para usar tudo?**
Não para abrir, mas sim para várias funções: varredura de rede, SFC/DISM, Defender, firewall, entre outras. Recomendamos executar como administrador.

---

## Visão geral e nota de saúde

**O que é a nota de saúde (0-100)?**
É uma pontuação baseada em três verificações: ameaças (varredura), hardware e segurança do Windows. 85 ou mais = tudo certo. 60 a 84 = precisa de atenção. Abaixo de 60 = ação necessária.

**Como faço uma varredura completa?**
Vá na aba Início e clique em "Verificar tudo", ou abra a aba Visão geral e clique em "Verificação completa". O app escaneia processos, rede e inicialização em busca de mineradores e programas suspeitos.

**O que significam ALTO, MÉDIO e BAIXO?**
São níveis de risco dos achados:
- ALTO: nome de minerador conhecido ou comando de mineração. Ação imediata recomendada.
- MÉDIO: programa rodando de pasta suspeita sem assinatura digital, ou conexão em porta de pool de mineração.
- BAIXO: arquivo assinado em pasta incomum, ou processo com CPU acima do limite configurado.

---

## Limpeza

**Como limpar arquivos temporários?**
Vá na aba Limpeza. O app calcula quanto pode ser removido de Temporários do usuário, Temporários do Windows, Relatórios de falha e Cache de sombras da GPU. Depois gere um token de confirmação e clique em Executar. Arquivos em uso são ignorados automaticamente.

**O que fazer se o disco estiver com pouco espaço?**
Use a aba Limpeza para remover temporários, ou "Limpar a cache do Windows Update" na Manutenção. Veja também as "Pastas maiores" para identificar o que ocupa espaço.

---

## Segurança do Windows (uso, não detalhes internos)

**Como ligar a proteção em tempo real do Defender?**
Na aba Segurança, se a proteção estiver desligada, aparece a correção "Ligar proteção". Clique para aplicar.

**Como atualizar as definições de vírus?**
Na aba Segurança, use a correção "Atualizar definições". Precisa de internet.

**Como ligar o Firewall do Windows?**
Na aba Segurança, se algum perfil estiver desligado, aparece a correção "Ligar firewall". Clique para aplicar.

**O que é SMBv1 e por que desligar?**
É um protocolo antigo e vulnerável. Se estiver ligado (crítico), aparece a correção "Desativar SMBv1". Isso protege contra ataques, mas aparelhos muito antigos (NAS, impressoras antigas) podem sumir da rede.

---

## Manutenção

**Como atualizar meus programas?**
Na aba Manutenção, use "Ver programas desatualizados" (winget) para listar, ou "Atualizar todos os programas (winget)" para atualizar de uma vez. Também pode abrir o Windows Update diretamente.

**Como reiniciar o Explorer se a barra de tarefas travar?**
Na aba Manutenção, execute a tarefa "Reiniciar o Explorer". A barra de tarefas e ícones somem por alguns segundos e voltam sozinhos.

**O que faz o MRT?**
É a ferramenta de remoção de software malicioso da Microsoft. Complementa o antivírus, não substitui. Pode fazer verificação rápida ou completa.

---

## Quarentena

**O que é a quarentena?**
É um local seguro onde o app move arquivos suspeitos em vez de apagá-los imediatamente. Você pode restaurar o arquivo ao local original ou excluí-lo definitivamente. Arquivos do Windows nunca entram na quarentena.

---

## Histórico e relatório

**Como ver o histórico do meu PC?**
Na aba Histórico você vê gráficos de CPU, memória, rede e resultados de varreduras ao longo do tempo.

**Como gerar um relatório?**
Na aba Relatório, você gera um resumo completo da saúde do PC para imprimir ou salvar em PDF.

---

## Configurações

**Como configurar a varredura automática?**
Vá em Configurações. Pode ativar/desativar, definir o intervalo em minutos e escolher se quer notificações.

**O que são exceções (ignorar)?**
São caminhos que o app ignora nas varreduras. Útil para arquivos que você sabe que são seguros mas o app marca como suspeitos.

**Como configurar o VirusTotal?**
Vá em Configurações e insira sua chave da API do VirusTotal. Depois, nas varreduras, você pode consultar o VirusTotal para cada achado executável.

---

## Dúvidas comuns

**O app envia meus dados para a internet?**
Não. Tudo roda localmente no seu PC. A única conexão externa é se você usar o VirusTotal (opcional).

**Como desligar o app completamente?**
Se a varredura automática estiver ligada, o app fica ativo em segundo plano. Desative a varredura automática em Configurações se quiser que ele encerre ao fechar a janela.
