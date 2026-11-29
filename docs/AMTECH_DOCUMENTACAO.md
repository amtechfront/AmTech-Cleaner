# AmTech Cleaner - Documentação Completa

Documentação de uso e referência do painel AmTech Cleaner.
Útil para o chatbot interno responder dúvidas de usabilidade.

---

## 1. Visão Geral

O **AmTech Cleaner** é um aplicativo desktop para Windows que monitora a saúde do computador, busca ameaças (mineradores, processos suspeitos), verifica segurança do Windows, executa tarefas de manutenção e limpa arquivos temporários.

- Interface: React + Vite (compilada em `frontend/dist`)
- Backend: Python + Flask (`server.py`)
- Banco de dados: SQLite (`data/historico.db`)
- Porta padrão: `http://127.0.0.1:5050`
- Executável: `AmTechCleaner.exe` (PyInstaller, UAC admin)
- Linguagem: Português do Brasil

---

## 2. Como Iniciar

### Desenvolvimento
```bash
# Instalar dependências Python
py -m pip install -r requirements.txt

# Compilar a interface (primeira vez ou após mudar o frontend)
cd frontend
# Se houver package-lock.json antigo (versões incompatíveis com Vite 8), apague-o:
rm -f package-lock.json
npm install --legacy-peer-deps
npm run build
cd ..

# Rodar o servidor
py server.py
# ou pelo script:
scripts\iniciar.bat
```

### Produção (executável)
- Execute `dist\AmTechCleaner.exe` como administrador.
- Abre em `http://127.0.0.1:5050`.

### Reinicie como administrador
Algumas funções precisam de admin (varredura de rede, SFC/DISM, Defender, etc.). Se não estiver elevado, o app avisa quando você tentar.

---

## 3. Abas da Interface

| Aba | Ícone | O que faz |
|-----|-------|-----------|
| **Visão geral** | painel | Nota de saúde do PC (0-100), status de ameaças/hardware/segurança, CPU/RAM/rede, alertas recentes, processos que mais usam CPU |
| **Segurança** | escudo | Antivírus (Defender), firewall, UAC, RDP, SMBv1, Secure Boot, contas administradoras |
| **Hardware** | chip | Discos (S.M.A.R.T.), memória, CPU/GPU, temperatura, sensores reais, erros do sistema |
| **Rede** | globo | Conexões ativas, portas abertas, resumo por processo, portas de pool de mineração |
| **Histórico** | gráfico | Evolução de CPU, RAM, rede, varreduras e métricas ao longo do tempo |
| **Limpeza** | lixeira | Arquivos temporários, pastas maiores, liberar espaço |
| **Manutenção** | ferramenta | Catálogo de tarefas: DNS, IP, rede, SFC, DISM, CHKDSK, winget, Windows Update, MRT, Defender, otimizar disco, Explorer, Store |
| **Relatório** | arquivo | Resumo completo para imprimir ou salvar em PDF |
| **Configurações** | ajustes | Varredura automática, exceções (ignorar), chave VirusTotal, limite de CPU |

> Total: **10 abas** (a aba "Início" foi descontinuada; o ponto de entrada é a "Visão geral").

---

## 4. Funcionalidades Detalhadas

### 4.1 Verificação completa (Varredura)
- **O que faz:** Escaneia processos, rede, inicialização do Windows e tarefas agendadas procurando mineradores de criptomoeda e programas suspeitos.
- **Como usar:** Clique em "Verificação completa" na aba "Visão geral".
- **Níveis de risco:** ALTO (minerador conhecido/comando de mineração), MEDIO (pasta suspeita, sem assinatura), BAIXO (arquivo assinado em pasta estranha).
- **Ações sobre cada achado:** Abrir pasta, Encerrar processo, Desativar inicialização, Colocar na quarentena, Adicionar às exceções (ignorar).
- **VirusTotal:** Se você cadastrar a chave da API em Configurações, o app consulta o VirusTotal por hash SHA-256 de executáveis suspeitos.

### 4.2 Segurança do Windows
Verifica:
- **Antivírus:** Defender ativo, proteção em tempo real, idade das definições, última verificação rápida, proteção contra adulteração.
- **Firewall:** Perfis Domain/Private/Public ligados ou desligados.
- **Sistema:** UAC, reinício pendente, RDP, SMBv1, Secure Boot, contas administradoras.
- **Correções rápidas:** Ligar proteção em tempo real, atualizar definições, verificar agora, ligar firewall, limpar temporários, ligar UAC, desligar RDP, desativar SMBv1, reiniciar PC.

### 4.3 Saúde do Hardware
- **Discos:** Saúde S.M.A.R.T., temperatura, desgaste (SSD), erros de leitura/escrita, tempo ligado, espaço livre por partição.
- **Memória:** Uso de RAM, arquivo de paginação, pentes de memória.
- **CPU/GPU:** Processador, temperatura da placa-mãe, GPU (se tiver nvidia-smi).
- **Sensores reais:** LibreHardwareMonitor / OpenHardwareMonitor (temperaturas e ventoinhas reais).
- **Erros do sistema:** Eventos críticos dos últimos 7 dias (disco, energia, WHEA, drivers de vídeo).

### 4.4 Rede
- Lista conexões estabelecidas (local ↔ remoto), identifica se é externa ou porta de pool de mineração.
- Mostra portas em escucha (LISTEN).
- Resumo por processo (quais processos mais se conectam).

### 4.5 Limpeza
- Calcula arquivos removíveis em: Temporários do usuário, Temporários do Windows, Relatórios de falha, Cache de sombras da GPU.
- **Duas etapas:** Gere um token de confirmação (`/api/limpeza/confirmar`) e depois execute. Isso evita limpeza acidental.
- Mostra pastas maiores no perfil do usuário.

### 4.6 Manutenção (Catálogo de Tarefas)
Tarefas disponíveis (executadas em segundo plano com saída ao vivo):

| ID | Nome | Categoria | Admin | Risco |
|----|------|-----------|-------|-------|
| `dns_limpar` | Limpar cache de DNS | Rede | Sim | Baixo |
| `ip_renovar` | Renovar endereço IP | Rede | Sim | Baixo |
| `rede_resetar` | Redefinir rede do Windows | Rede | Sim | Médio (reincia) |
| `sfc` | Verificar arquivos do Windows (SFC) | Reparo | Sim | Baixo |
| `dism` | Reparar imagem do Windows (DISM) | Reparo | Sim | Baixo |
| `chkdsk` | Verificar o disco (CHKDSK) | Reparo | Sim | Baixo |
| `mem_diag` | Testar memória RAM | Reparo | Sim | Baixo |
| `winget_listar` | Ver programas desatualizados | Atualizações | Não | Baixo |
| `winget_todos` | Atualizar todos os programas (winget) | Atualizações | Sim | Médio |
| `wu_abrir` | Abrir Windows Update | Atualizações | Não | Baixo |
| `wu_reparar` | Reparar cache do Windows Update | Atualizações | Sim | Médio |
| `mrt_abrir` | Abrir MRT (remoção Microsoft) | Segurança | Sim | Baixo |
| `mrt_rapida` | MRT verificação rápida | Segurança | Sim | Baixo |
| `mrt_completa` | MRT verificação completa | Segurança | Sim | Baixo |
| `defender_completa` | Verificação completa do Defender | Segurança | Sim | Baixo |
| `otimizar` | Otimizar disco (TRIM/desfragmentar) | Disco | Sim | Baixo |
| `cleanmgr_abrir` | Abrir Limpeza de Disco | Disco | Não | Baixo |
| `explorer_reiniciar` | Reiniciar Explorer | Sistema | Não | Baixo |
| `loja_limpar` | Limpar cache da Microsoft Store | Sistema | Não | Baixo |

### 4.7 Quarentena
- Move arquivos suspeitos para uma pasta isolada (`core/quarentena/` ou `%APPDATA%\AmTechCleaner\quarentena`).
- Arquivos do Windows nunca podem ser colocados em quarentena.
- Ações: Restaurar (volta ao local original, se não houver conflito), Excluir (apaga definitivamente).

### 4.8 Histórico
- Armazena amostras de CPU/RAM/rede a cada 30s (monitor em segundo plano).
- Armazena resultados de varreduras e métricas de saúde.
- Exibe gráficos de evolução dos últimos 24h (ou período escolhido).
- Dados antigos são limpos automaticamente (amostras > 30 dias, alertas > 90 dias, etc.).

### 4.9 Relatório
- Gera um resumo completo da saúde do PC: nota geral, status de cada seção, achados recentes, configurações.
- Pode ser impresso ou salvo como PDF.

### 4.10 Configurações
- **Varredura automática:** Ativar/desativar, intervalo (minutos), notificar.
- **Exceções (ignorar):** Lista de caminhos que o app ignora na varredura.
- **Limite de CPU:** Acima de qual % um processo é candidato a suspeito (padrão: 60%).
- **Idade mínima para limpeza:** Quantas horas um arquivo deve ter para ser considerado removível (padrão: 24h).
- **Chave VirusTotal:** Armazenada criptografada (Fernet com chave derivada via Argon2id + salt + pepper) em disco.

### 4.11 Assistente e Modo Ajuda

- **Avatar do AmTechBot** — SVG direto (não girar a logo inteira), com íris que segue o mouse, respiração suave, arco que gira ao redor quando o app está trabalhando, brilho na cor do estado (ok/atencao/critico/falando)
- **Modo ajuda** — clique no avatar para ligar/desligar. Quando ligado, aparece um ponto verde no botão e um balão explicativo. Passe o mouse sobre botões, cartões e etiquetas para ver o que cada um faz. Clique novamente no avatar para desligar.
- **Verificação completa** — ao clicar, o avatar brilha e um arco gira em volta dele. Ao terminar, volta ao normal. Se alguma parte falhar, aparece um aviso vermelho dizendo qual.

---

## 5. Segurança da Aplicação

- **Token de sessão:** Gerado na primeira execução, armazenado criptografado (`session.key`). Obrigatório em requisições mutantes (POST/PUT/DELETE) via header `X-Session-Token` ou body `session_token`.
- **CSRF:** Token obrigatório no body (`csrf_token`) e no header `X-CSRFToken` para requisições mutantes. Gerado em `/api/csrf`.
- **Origem:** Apenas `http://127.0.0.1:5050` e `http://localhost:5050` são permitidas como origem.
- **Rate limiting:** Máximo 30 requisições por IP por janela de 60 segundos.
- **Headers de segurança:** `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store`.
- **Hosts permitidos:** Apenas `127.0.0.1:5050` e `localhost:5050`.
- **Criptografia de dados sensíveis:** Chave mestre derivada via **Argon2id** (KDF) a partir de `pepper` secreto + `salt` aleatório por operação. Usada com **Fernet** para cifrar/descifrar dados (chave VirusTotal, token de sessão). Sem o `pepper.key` não é possível descriptografar.

---

## 6. Endpoints da API

| Método | Endpoint | Descrição | Auth | CSRF |
|--------|----------|-----------|------|------|
| GET | `/api/info` | Versão, modo empacotado, admin | Não | Não |
| GET | `/api/session/token` | Token de sessão | Não | Não |
| POST | `/api/csrf` | Token CSRF | Não | Não |
| GET | `/api/live` | Dados ao vivo (CPU, RAM, rede, top processos) | Não | Não |
| GET | `/api/scan` | Executa varredura completa | Não | Não |
| GET | `/api/saude` | Verificação de saúde do hardware | Não | Não |
| GET | `/api/seguranca` | Verificação de segurança do Windows | Não | Não |
| GET | `/api/rede` | Conexões de rede | Não | Não |
| GET | `/api/alertas` | Lista alertas | Não | Não |
| POST | `/api/alertas/lidos` | Marca alertas como lidos | Sim | Sim |
| GET | `/api/historico` | Séries históricas | Não | Não |
| GET | `/api/historico/metrica` | Série de uma métrica específica | Não | Não |
| GET/POST | `/api/config` | Ler/atualizar configurações | Não (GET) / Sim (POST) | Sim (POST) |
| POST | `/api/acao` | Ação sobre achado (abrir/encerrar/desativar/quarentena/ignorar) | Sim | Sim |
| POST | `/api/corrigir` | Aplicar ou desfazer correção | Sim | Sim |
| GET | `/api/quarentena` | Lista itens em quarentena | Não | Não |
| POST | `/api/quarentena/<acao>` | Restaurar ou excluir item da quarentena | Sim | Sim |
| GET | `/api/manutencao` | Lista tarefas e job atual | Não | Não |
| POST | `/api/manutencao/executar` | Inicia uma tarefa de manutenção | Sim | Sim |
| POST | `/api/manutencao/cancelar` | Cancela tarefa em andamento | Sim | Sim |
| GET | `/api/limpeza` | Calcula arquivos removíveis | Não | Não |
| POST | `/api/limpeza/confirmar` | Gera token de confirmação | Sim | Não |
| POST | `/api/limpeza/executar` | Executa limpeza (precisa do token) | Sim | Sim |
| GET | `/api/limpeza/pastas` | Pastas maiores | Não | Não |
| POST | `/api/vt` | Consulta VirusTotal de um achado | Sim | Sim |
| POST | `/api/sair` | Encerra o servidor graceful | Sim | Sim |
| POST | `/api/fechando` | Avisa que a janela está fechando | Não | Não |
| POST | `/api/chat` | Chatbot (pergunta sobre uso do app) | Não | Não |

---

## 7. Perguntas e Respostas (para o chatbot)

Abaixo estão as perguntas mais comuns e as respostas que o chatbot deve dar.

### Q: Como faço uma varredura completa?
**A:** Vá na aba **Visão geral** e clique no botão "Verificação completa". O app vai escanear processos, rede e inicialização em busca de mineradores e programas suspeitos. Leva alguns segundos.

### Q: O que significam as cores ALTO, MÉDIO e BAIXO?
**A:** São níveis de risco dos achados da varredura:
- **ALTO:** Nome de minerador conhecido ou linha de comando de mineração. Ação imediata recomendada.
- **MÉDIO:** Programa rodando de pasta suspeita sem assinatura digital, ou conexão em porta de pool de mineração.
- **BAIXO:** Arquivo assinado em pasta incomum, ou processo com CPU acima do limite configurado.

### Q: Como limpar arquivos temporários?
**A:** Vá na aba **Limpeza**. O app calcula quanto pode ser removido de Temporários do usuário, Temporários do Windows, Relatórios de falha e Cache de sombras da GPU. Depois gere um token de confirmação e clique em Executar. Arquivos em uso são ignorados automaticamente.

### Q: Preciso ser administrador para usar tudo?
**A:** Não para abrir o app, mas **sim** para várias funções: varredura de rede, SFC/DISM, CHKDSK, Defender, firewall, UAC, winget, entre outras. Se você tentar algo que precisa de admin sem estar elevado, o app avisa. Recomendamos executar como administrador.

### Q: Como atualizar meus programas?
**A:** Na aba **Manutenção**, use "Ver programas desatualizados" (winget) para listar, ou "Atualizar todos os programas (winget)" para atualizar de uma vez. Também pode abrir o Windows Update diretamente.

### Q: O que é a quarentena?
**A:** É um local seguro onde o app move arquivos suspeitos em vez de apagá-los imediatamente. Você pode restaurar o arquivo ao local original ou excluí-lo definitivamente. Arquivos do Windows (pasta Windows, Program Files) nunca entram na quarentena.

### Q: Como configurar o VirusTotal?
**A:** Vá em **Configurações**, insira sua chave da API do VirusTotal. Ela será armazenada criptografada. Depois, nas varreduras, você pode consultar o VirusTotal para cada achado executável.

### Q: O que significa a nota de saúde (0-100)?
**A:** É uma pontuação baseada nas três verificações: ameaças (scan), hardware (saúde) e segurança do Windows. Cada problema crítico ou de atenção reduz pontos. 85+ = tudo certo, 60-84 = precisa de atenção, abaixo de 60 = ação necessária.

### Q: Como ver o histórico do meu PC?
**A:** Na aba **Histórico** você vê gráficos de CPU, memória, rede e resultados de varreduras ao longo do tempo. Você pode escolher ver as últimas 24h ou mais dias.

### Q: Como reiniciar o Explorer se a barra de tarefas travar?
**A:** Na aba **Manutenção**, execute a tarefa "Reiniciar o Explorer". A barra de tarefas e ícones somem por alguns segundos e voltam sozinhos.

### Q: O que fazer se o disco estiver com pouco espaço?
**A:** Use a aba **Limpeza** para remover temporários, ou "Limpar a cache do Windows Update" na Manutenção. Também veja as "Pastas maiores" para identificar o que ocupa espaço.

### Q: Como desligar o SMBv1?
**A:** Na aba **Segurança**, se o SMBv1 estiver ligado (crítico), aparece a correção "Desativar SMBv1". Clique para aplicar. Isso protege contra vulnerabilidades antigas, mas pode fazer aparelhos muito antigos (NAS, impressoras antigas) sumirem da rede.

### Q: O app envia meus dados para a internet?
**A:** Não. Tudo roda localmente no seu PC. A única conexão externa é se você usar o VirusTotal (opcional, precisa configurar a chave em Configurações). Os dados de histórico ficam no SQLite local.

### Q: Como desligar o app completamente?
**A:** Clique no botão de encerrar no servidor (ou use o menu do sistema). Se a varredura automática estiver ligada, o app fica ativo em segundo plano. Desative a varredura automática em Configurações se quiser que ele encerre ao fechar a janela.

---

## 8. Estrutura de Pastas do Projeto

```text
AmTechCleaner/
├── server.py              # Backend Flask (API + servidor)
├── requirements.txt       # Dependências Python
├── .gitignore             # Arquivos ignorados pelo git
├── .gitattributes         # Configuração de fim de linha
├── CHANGELOG.md           # Registro de versões e mudanças
├── docs/CHANGELOG.md      # Mudanças da versão 2.0.0 (movido de MUDANCAS.md)
├── AmTechCleaner_root.spec  # Spec PyInstaller (caminhos corrigidos, UAC admin)
├── config/                # Arquivos do PyInstaller (.spec, .manifest)
├── core/                  # Pacote Python com módulos de negócio
│   ├── __init__.py
│   ├── __main__.py
│   ├── auditoria.py       # Log de segurança
│   ├── auth.py            # Token de sessão + CSRF
│   ├── caminhos.py        # Pastas do programa
│   ├── config.py          # Configurações
│   ├── cripto.py          # Fernet (chaves cifradas, derivação via Argon2id + salt + pepper)
│   ├── db.py              # SQLite (historico.db)
│   ├── limpeza.py         # Arquivos temporários
│   ├── correcoes.py       # Correções rápidas
│   ├── quarentena.py      # Isolar/restaurar/excluir arquivos
│   ├── saude.py           # Saúde do hardware
│   ├── seguranca.py       # Segurança do Windows
│   ├── varredura.py       # Varredura de ameaças
│   └── manutencao.py      # Tarefas de manutenção
├── data/                  # historico.db (movido da raiz)
├── docs/                  # Documentação (este arquivo)
├── scripts/               # build.bat, iniciar.bat
├── frontend/              # Interface React (Vite)
│   ├── src/
│   │   ├── App.jsx        # Componente principal (rotas/abas)
│   │   ├── styles.css     # Estilos (dark/light mode)
│   │   ├── api.js         # Cliente da API (auth, CSRF)
│   │   ├── ui.jsx         # Componentes de UI
│   │   ├── icons.jsx      # Ícones SVG (inclui sol, lua, fechar)
│   │   ├── Avatar.jsx     # Avatar do assistente (logo AmTechBot, olho segue mouse)
│   │   ├── Assistente.jsx # Modo ajuda + avatar no slot da marca
│   │   ├── abas/          # 10 páginas por aba (sem Início)
│   │   ├── slots.js       # Registro de slots do avatar
│   │   └── ...            # (Inicio.jsx e orbita.js removidos)
│   ├── dist/              # Build compilado
│   ├── package.json       # @vitejs/plugin-react ^4.3.0, vite ^6.0.0, vitest ^4.1.12
│   └── vite.config.js
├── dist/                  # Executável gerado (AmTechCleaner.exe)
└── .github/               # CI/CD e templates
```

---

Fim da documentação.