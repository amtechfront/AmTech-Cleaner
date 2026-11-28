# AmTech Cleaner

Utilitário de sistema local para Windows que combina varredura de ameaças, verificação de hardware, segurança do Windows, limpeza de arquivos temporários, quarentena de arquivos suspeitos e manutenção automática — tudo em uma interface web rodando em `http://127.0.0.1:5050`.

## Visão geral

O **AmTech Cleaner** é um aplicativo desktop construído com **Flask (backend)** + **React (frontend)**, empacotado com **PyInstaller** para distribuição como executável Windows com privilégios de administrador (UAC).

Ele roda apenas em `localhost` (superfície de ataque limitada) e executa ações privilegiadas no sistema quando iniciado como administrador.

## Funcionalidades

| Módulo | O que faz |
|--------|-----------|
| **Visão geral** | Nota de saúde do PC (0-100), CPU, memória, rede, portas de mineração, alertas recentes, processos que mais usam CPU, status do servidor |
| **Segurança** | Varredura de ameaças (processos, rede, inicialização, tarefas agendadas, assinatura digital, VirusTotal), segurança do Windows (Defender, firewall, UAC, RDP, SMBv1), quarentena |
| **Hardware** | Saúde de discos (S.M.A.R.T.), memória, temperaturas de CPU/GPU/placa-mãe, erros do sistema (últimos 7 dias), sensores reais (LibreHardwareMonitor) |
| **Rede** | Velocidade de download/upload, conexões ativas, portas abertas, detecção de portas de pool de mineração |
| **Limpeza** | Arquivos temporários (usuário, Windows, crash dumps, cache de GPU), pastas maiores do perfil |
| **Manutenção** | DNS, IP, SFC, DISM, CHKDSK, winget, Windows Update, MRT, Defender, otimização de disco, Explorer, loja Microsoft |
| **Histórico** | Gráficos de CPU/RAM/rede, métricas de temperatura e desgaste, últimas varreduras, histórico de ações |
| **Configurações** | Varredura automática, sensibilidade, chave VirusTotal, exceções, notificações, backup/restauração, status do servidor |
| **Chatbot** | Assistente interno baseado em documentação de usabilidade (responde apenas perguntas de uso, nunca expõe dados sensíveis) |

## Novas funcionalidades (versão atual)

- **Avatar do AmTechBot** — logo vetorial do assistente com animação de pulso e glow quando o app está trabalhando
- **Light mode** — tema claro totalmente ajustado (cores de botões, sombras, bolhas dos módulos, foco de inputs)
- **Chatbot corrigido** — endpoint CSRF corrigido, o chat funciona normalmente
- **Histórico de ações** (`/api/acoes`) — lista todas as ações executadas no sistema
- **Teste de chave VirusTotal** (`/api/vt/testar`) — verifica se a chave cadastrada funciona
- **Teste de notificação Windows** (`/api/notificar/testar`) — envia notificação de teste do sistema
- **Backup e restauração** (`/api/backup`, `/api/restaurar`) — exporta/importa configurações em JSON
- **Status do servidor** (`/api/sistema/status`) — uptime, CPU, RAM, porta, versão
- **Renovar token de sessão** (`/api/token/renovar`) — invalida o token antigo e gera um novo

## Segurança

- Token de sessão obrigatório em requisições mutantes (POST/PUT/DELETE)
- CSRF: token no body + header `X-CSRFToken`
- Rate limiting simples por IP (30 requisições por minuto)
- Validação de `Origin`/`Referer` em requisições mutantes
- Chave VirusTotal criptografada em disco (Fernet)
- Graceful shutdown (sem `os._exit`)
- Cabeçalhos de segurança HTTP (`X-Content-Type-Options`, `X-Frame-Options`, etc.)
- Auditoria de ações (arquivo de log + SQLite)
- WAL mode no SQLite
- Validação de caminho na restauração de quarentena (não permite restaurar em diretórios do sistema)

> **Aviso:** O programa roda com privilégios de administrador e executa comandos do sistema. Use apenas em máquinas de confiança.

## Pré-requisitos

- Windows 10 ou 11
- Python 3.14 (ou 3.11+)
- Pip/uv
- Node.js + npm (para o frontend)

## Instalação em desenvolvimento

```bash
# 1. Clone o repositório
git clone https://github.com/amtechfront/AmTech-Cleaner.git
cd AmTech-Cleaner

# 2. Instale dependências Python
py -m pip install -r requirements.txt

# 3. Instale dependências do frontend
cd frontend
npm install
cd ..

# 4. Compile o frontend
cd frontend
npm run build
cd ..

# 5. Execute o servidor
py server.py
```

O painel abrirá em: **http://127.0.0.1:5050**

## Geração do executável

O projeto inclui arquivos `.spec` do PyInstaller para gerar o `.exe` com ícone e manifesto de administrador:

```bash
# No Windows, execute como administrador
py -m PyInstaller config/AmTechCleaner.spec
```

O executável será gerado em `dist/AmTechCleaner.exe` (ou no caminho configurado no `.spec`).

## Estrutura do projeto

```
AmTechCleaner/
├── server.py                 # Servidor Flask principal
├── requirements.txt          # Dependências Python
├── .gitignore                # Arquivos ignorados pelo git
├── .gitattributes            # Configuração de fim de linha (CRLF/LF)
├── config/                   # Configurações do PyInstaller (.spec, .manifest)
├── core/                     # Lógica de negócio (pacote Python)
│   ├── __init__.py
│   ├── auth.py               # Autenticação e CSRF
│   ├── caminhos.py           # Caminhos de arquivos (empacotado vs desenvolvimento)
│   ├── config.py             # Configurações salvas (config.json)
│   ├── correcoes.py          # Correções automáticas do Windows
│   ├── cripto.py             # Criptografia Fernet
│   ├── db.py                 # Banco SQLite (histórico, alertas, ações)
│   ├── limpeza.py            # Limpeza de temporários e pastas maiores
│   ├── manutencao.py         # Tarefas de manutenção do Windows
│   ├── quarentena.py         # Quarentena de arquivos suspeitos
│   ├── saude.py              # Verificação de hardware
│   ├── seguranca.py          # Segurança do Windows (Defender, firewall, etc.)
│   └── varredura.py          # Varredura de ameaças e VirusTotal
├── frontend/                 # Interface React + Vite
│   ├── src/
│   │   ├── App.jsx           # Componente principal
│   │   ├── api.js            # Cliente da API
│   │   ├── styles.css        # Estilos (dark/light mode)
│   │   ├── Avatar.jsx        # Avatar do assistente (logo AmTechBot)
│   │   ├── Assistente.jsx    # Assistente de ajuda contextual
│   │   ├── Chat.jsx          # Chatbot interno
│   │   ├── icons.jsx         # Ícones SVG
│   │   ├── orbita.js         # Geometria do painel em órbita
│   │   ├── slots.js          # Slots do avatar (lateral/hub)
│   │   ├── ajuda.js          # Textos de ajuda contextual
│   │   ├── modal.jsx         # Modais de confirmação
│   │   ├── ui.jsx            # Componentes de UI reutilizáveis
│   │   ├── abas/             # Páginas da aplicação
│   │   └── ...
│   └── vite.config.js
├── docs/                     # Documentação
│   ├── CHAT_DOCUMENTACAO.md  # Base de conhecimento do chatbot
│   └── REVISAO_SEGURANCA.md  # Revisão de segurança do projeto
├── scripts/                  # Scripts auxiliares (iniciar.bat, build.bat)
└── .github/                  # CI/CD e templates
    ├── workflows/
    │   └── ci.yml            # Pipeline CI/CD (lint, security, build, deploy)
    ├── dependabot.yml        # Atualizações automáticas de dependências
    ├── PULL_REQUEST_TEMPLATE.md
    ├── ISSUE_TEMPLATE/
    │   ├── bug_report.md
    │   └── feature_request.md
    └── CODEOWNERS            # Responsabilização por áreas de código
```

## Endpoints da API

Principais endpoints (todos sob `http://127.0.0.1:5050/api`):

| Endpoint | Método | Descrição | Auth |
|----------|--------|-----------|------|
| `/api/info` | GET | Versão, admin, empacotado | Não |
| `/api/session/token` | GET | Obter token de sessão | Não |
| `/api/csrf` | POST | Obter token CSRF | Não |
| `/api/scan` | GET | Varredura de ameaças | Não |
| `/api/saude` | GET | Saúde do hardware | Não |
| `/api/seguranca` | GET | Segurança do Windows | Não |
| `/api/rede` | GET | Conexões de rede | Não |
| `/api/alertas` | GET | Alertas recentes | Não |
| `/api/historico` | GET | Histórico de amostras | Não |
| `/api/config` | GET/POST | Configurações | Sim |
| `/api/acao` | POST | Ações sobre achados (encerrar, quarentena, ignorar, etc.) | Sim |
| `/api/corrigir` | POST | Aplicar correções (Defender, firewall, UAC, etc.) | Sim |
| `/api/quarentena` | GET/POST | Listar/gerenciar quarentena | Sim |
| `/api/manutencao` | GET/POST | Tarefas de manutenção | Sim |
| `/api/limpeza` | GET/POST | Limpeza de temporários | Sim |
| `/api/vt` | POST | Consultar VirusTotal | Sim |
| `/api/chat` | POST | Chatbot interno | Sim |
| `/api/acoes` | GET | Histórico de ações | Sim |
| `/api/vt/testar` | POST | Testar chave VirusTotal | Sim |
| `/api/notificar/testar` | POST | Testar notificação Windows | Sim |
| `/api/backup` | GET | Exportar configurações | Sim |
| `/api/restaurar` | POST | Importar configurações | Sim |
| `/api/sistema/status` | GET | Status do servidor | Sim |
| `/api/token/renovar` | POST | Renovar token de sessão | Sim |

## Variáveis de ambiente

| Variável | Descrição | Padrão |
|----------|-----------|--------|
| `AMTECH_SEM_ADMIN` | Desativa a elevação automática de administrador | Não definido |
| `AMTECH_NO_ADMIN` | Desativa a elevação automática de administrador | Não definido |
| `APPDATA` | Pasta de dados do Windows (usada quando empacotado) | Padrão do Windows |

## Contribuindo

1. Faça um fork do repositório
2. Crie uma branch para sua feature (`git checkout -b feature/minha-feature`)
3. Commit suas mudanças (`git commit -m 'Adiciona minha feature'`)
4. Push para a branch (`git push origin feature/minha-feature`)
5. Abra um Pull Request

## Licença

Projeto privado — uso interno.

## Suporte

Para problemas ou sugestões, abra uma issue no repositório do GitHub.

## CI/CD e Segurança

O projeto utiliza **GitHub Actions** para integração contínua:

- **Pipeline**: `.github/workflows/ci.yml`
- **Gatilho**: `push` e `pull_request` na branch `main`
- **Jobs**:
  1. `lint-and-format` — flake8, black, isort no Python
  2. `security-audit` — `pip-audit` para vulnerabilidades nas dependências Python
  3. `build-and-test` — `py_compile`, `npm ci`, `npm run build`, upload de artifact
  4. `deploy` — deploy simulado (apenas na branch `main`)
- **Dependabot**: atualizações automáticas de dependências Python (pip) e Node.js (npm)

Os resultados do pipeline podem ser visualizados na aba **Actions** do repositório no GitHub.

### Padrão de Commits (Conventional Commits)

Este projeto segue o padrão [Conventional Commits](https://www.conventionalcommits.org/):

```
<tipo>(<escopo>): <descrição>
```

Tipos: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `security`

Exemplo: `feat(api): adiciona endpoint /api/acoes`

### Branch Protection

A branch `main` está protegida:
- Requer Pull Request com pelo menos 1 revisão aprovada
- Requer status checks do CI passando
- Conversas do PR devem ser resolvidas antes do merge
- Não permite force push nem exclusão
