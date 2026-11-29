# AmTech Cleaner

Utilitário de sistema profissional para Windows que combina varredura de ameaças, verificação de hardware, segurança do Windows, limpeza de arquivos temporários, quarentena de arquivos suspeitos e manutenção automática — tudo em uma interface web rodando em `http://127.0.0.1:5050`.

## 📋 Visão geral

O **AmTech Cleaner** é um aplicativo desktop construído com **Flask (backend)** + **React (frontend)**, empacotado com **PyInstaller** para distribuição como executável Windows com privilégios de administrador (UAC).

Ele roda apenas em `localhost` (superfície de ataque limitada) e executa ações privilegiadas no sistema quando iniciado como administrador.

## 🏷️ Versionamento

Este projeto adota **Versionamento Semântico (SemVer)**: `MAJOR.MINOR.PATCH`

| Versão | Status | Data | Descrição |
|--------|--------|------|-----------|
| **2.0.0** | Em desenvolvimento | — | Arquitetura profissional, login de usuário, banco de dados relacional, JWT |
| **1.0.0** | Estável | 28/11/2026 | Versão inicial com varredura, saúde, segurança, limpeza, quarentena, manutenção |
| **0.1.0** | Planejado | — | Roadmap: autenticação, PostgreSQL, monitoramento em tempo real, API pública |

## 🚀 Funcionalidades

### Versão 1.0.0 (Atual)

| Módulo | O que faz |
|--------|-----------|
| **Visão geral** | Nota de saúde do PC (0-100), CPU, memória, rede, portas de mineração, alertas recentes, status do servidor |
| **Segurança** | Varredura de ameaças, segurança do Windows (Defender, firewall, UAC, RDP, SMBv1), quarentena |
| **Hardware** | Saúde de discos (S.M.A.R.T.), memória, temperaturas, erros do sistema |
| **Rede** | Velocidade, conexões ativas, portas abertas, detecção de pools de mineração |
| **Limpeza** | Arquivos temporários, pastas maiores do perfil |
| **Manutenção** | DNS, IP, SFC, DISM, CHKDSK, winget, Windows Update, MRT, Defender |
| **Histórico** | Gráficos, métricas, últimas varreduras, histórico de ações |
| **Configurações** | Varredura automática, sensibilidade, VirusTotal, exceções, notificações |
| **Chatbot** | Assistente interno baseado em documentação de usabilidade |

#### Melhorias recentes (v1.0.0+)

- **Avatar animado do AmTechBot** — SVG direto com íris, olho que segue o mouse, arco que gira quando o app está trabalhando, brilho na cor do estado, sem girar a logo inteira
- **Avatar no menu lateral** — botão do avatar dentro do slot da marca, ao lado do texto "AmTech Cleaner", ponto verde quando o modo ajuda está ligado
- **Modo ajuda** — clique no avatar para ligar/desligar; passa o mouse sobre botões e cartões para ver explicações; balão com digitação simulada
- **Ícones sol/lua e fechar** — ícones SVG novos no tema toggle, aviso de falhas e botão de fechar
- **Badge de alertas não lidos** — aparece na aba "Visão geral" (corrigido de "inicio" para "visao")
- **Título da aba dinâmico** — muda conforme a seção selecionada (ex: "Manutenção · AmTech Cleaner")
- **Aviso de falhas** — se parte da verificação completa falhar, aparece um aviso vermelho dizendo qual
- **Tema claro com contraste** — botão principal com texto legível, ícones visíveis, cores de status ajustadas
- **Foco visível (teclado)** — outline em itens focados via teclado
- **Esqueleto de carregamento** — placeholder enquanto os dados não chegam
- **Faixa de cor nos cartões de status** — borda esquerda colorida (ok/atencao/critico)
- **Chatbot corrigido** — endpoint CSRF corrigido (catch-22 resolvido), o chat funciona normalmente
- **Rate limiting apenas em pontos críticos** — aplicado em auth, CSRF, configurações, ações mutantes, etc. Varreduras e leituras ficam livres
- **Segurança CSRF** — endpoint `/api/csrf` isento de validação própria e verificação de origem
- **Backend corrigido** — `schtasks` com timeout para não travar a varredura completa; `requirements.txt` corrigido (linha 1 corrompida); imports sem uso removidos em `server.py` e `core/manutencao.py`
- **Segurança de chaves** — novas `mestre.key` e `session.key` geradas, `.env` com `AMTECH_CHAVE_MESTRE` e `AMTECH_CHAVE_SESSION`, ambos no `.gitignore`

### Versão 2.0.0 (Roadmap - Em desenvolvimento)

- [ ] Sistema de autenticação de usuários (login, cadastro, recuperação de senha)
- [ ] Autenticação JWT com refresh tokens
- [ ] Controle de acesso baseado em roles (admin, operador, leitor)
- [ ] Banco de dados relacional (PostgreSQL/SQLite) com migrações (Alembic)
- [ ] Auditoria completa de todas as ações do usuário
- [ ] API REST versionada (/api/v1/, /api/v2/)
- [ ] Documentação automática da API (OpenAPI/Swagger)
- [ ] Testes automatizados (pytest backend, vitest frontend)
- [ ] Docker e Docker Compose
- [ ] Notificações em tempo real (WebSocket)

## 🔒 Segurança

### Implementado

- Token de sessão obrigatório em requisições mutantes
- CSRF: token no body + header `X-CSRFToken`
- Rate limiting por IP (30 req/min) — apenas em pontos críticos
- Validação de `Origin`/`Referer`
- Chave VirusTotal criptografada (Fernet)
- Graceful shutdown
- Cabeçalhos de segurança HTTP
- Auditoria de ações (log + SQLite)
- WAL mode no SQLite

### Planejado (v2.0.0)

- Hash de senhas com bcrypt (custo 12)
- Tokens JWT com expiração curta + refresh tokens
- Proteção contra SQL injection, XSS, CSRF
- Headers HSTS, CSP, X-Frame-Options
- Auditoria de autenticações

> **Aviso:** O programa roda com privilégios de administrador e executa comandos do sistema. Use apenas em máquinas de confiança.

### Rate Limiting

O rate limiting (30 req/min) é aplicado **apenas em pontos críticos** da API:

| Endpoint | Método | Rate Limit |
|----------|--------|------------|
| `/api/session/token` | POST | ✅ Sim |
| `/api/csrf` | POST | ✅ Sim |
| `/api/config` | POST | ✅ Sim |
| `/api/acao` | POST | ✅ Sim |
| `/api/corrigir` | POST | ✅ Sim |
| `/api/quarentena` | POST | ✅ Sim |
| `/api/manutencao` | POST | ✅ Sim |
| `/api/limpeza` | POST | ✅ Sim |
| `/api/vt` | POST | ✅ Sim |
| `/api/chat` | POST | ✅ Sim |
| `/api/sair` | POST | ✅ Sim |
| `/api/token/renovar` | POST | ✅ Sim |
| `/api/restaurar` | POST | ✅ Sim |

**Endpoints de leitura (scan, saude, rede, alertas, histórico, config GET) ficam livres** - varreduras de ameaças não são bloqueadas pelo rate limit.

## 🏗️ Arquitetura Alvo (v2.0.0+)

```
┌─────────────────────────────────────────────────────────────┐
│                    Frontend (React + TypeScript)            │
│  Login  │  Dashboard  │  Configurações  │  Relatórios      │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                 API Gateway (FastAPI/Flask)                 │
│  Auth (JWT)  │  Varredura  │  Manutenção  │  Relatórios    │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│              Camada de Serviço + Repositório                │
│  Usuários  │  Varreduras  │  Alertas  │  Auditoria         │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    Banco de Dados (PostgreSQL)              │
│  users  │  roles  │  scans  │  findings  │  audit_log      │
└─────────────────────────────────────────────────────────────┘
```

### Stack Tecnológica

| Camada | Ferramenta |
|--------|-----------|
| Backend | FastAPI + Python 3.14 |
| Frontend | React + TypeScript + Vite |
| Banco | PostgreSQL 16 |
| ORM | SQLAlchemy 2.0 |
| Migrações | Alembic |
| Autenticação | JWT + Refresh Tokens |
| Hash de senha | bcrypt |
| Testes | pytest + vitest |
| Container | Docker + Docker Compose |
| CI/CD | GitHub Actions |
| Segurança | pip-audit, npm audit |
| Documentação | OpenAPI/Swagger |

## 📦 Instalação em desenvolvimento

```bash
# 1. Clone o repositório
git clone https://github.com/amtechfront/AmTech-Cleaner.git
cd AmTech-Cleaner

# 2. Instale dependências Python
py -m pip install -r requirements.txt

# 3. Instale dependências do frontend
cd frontend
# Se houver package-lock.json antigo (versões incompatíveis com Vite 8), apague-o:
rm -f package-lock.json
npm install --legacy-peer-deps
cd ..

# 4. Compile o frontend
cd frontend
npm run build
cd ..

# 5. Execute o servidor
py server.py
```

O painel abrirá em: **http://127.0.0.1:5050**

## 🔧 Geração do executável

```bash
# No Windows, execute como administrador
py -m PyInstaller config/AmTechCleaner.spec
```

O executável será gerado em `dist/AmTechCleaner.exe`.

## 📁 Estrutura do projeto

```
AmTechCleaner/
├── server.py                 # Servidor Flask principal (v2.0.0)
├── requirements.txt          # Dependências Python
├── .gitignore                # Arquivos ignorados pelo git
├── .gitattributes            # Configuração de fim de linha
├── CHANGELOG.md              # Registro de versões e mudanças
├── config/                   # Configurações do PyInstaller
├── core/                     # Lógica de negócio Python
│   ├── auth.py               # Autenticação e CSRF
│   ├── config.py             # Configurações
│   ├── db.py                 # Banco SQLite
│   ├── limpeza.py            # Limpeza de temporários
│   ├── manutencao.py         # Manutenção do Windows
│   ├── quarentena.py         # Quarentena de arquivos
│   ├── saude.py              # Verificação de hardware
│   ├── seguranca.py          # Segurança do Windows
│   └── varredura.py          # Varredura de ameaças
├── frontend/                 # Interface React + Vite
│   ├── src/
│   └── vite.config.js
├── docs/                     # Documentação
├── scripts/                  # Scripts auxiliares
└── .github/                  # CI/CD e templates
    ├── workflows/ci.yml      # Pipeline CI/CD
    ├── dependabot.yml        # Atualizações automáticas
    ├── PULL_REQUEST_TEMPLATE.md
    ├── ISSUE_TEMPLATE/
    └── CODEOWNERS
```

## 🔗 Endpoints da API (v1)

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
| `/api/acao` | POST | Ações sobre achados | Sim |
| `/api/corrigir` | POST | Aplicar correções | Sim |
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

## 🌍 Variáveis de ambiente

| Variável | Descrição | Padrão |
|----------|-----------|--------|
| `AMTECH_SEM_ADMIN` | Desativa elevação automática de admin | Não definido |
| `AMTECH_NO_ADMIN` | Desativa elevação automática de admin | Não definido |
| `APPDATA` | Pasta de dados do Windows | Padrão do Windows |

## 🔄 CI/CD e Segurança

O projeto utiliza **GitHub Actions** para integração contínua:

- **Pipeline**: `.github/workflows/ci.yml`
- **Jobs**:
  1. `lint-and-format` — flake8, black, isort
  2. `security-audit` — `pip-audit` para vulnerabilidades Python
  3. `build-and-test` — `py_compile`, `npm ci`, `npm run build`
  4. `deploy` — deploy simulado (apenas na `main`)
- **Dependabot**: atualizações automáticas de dependências

Os resultados estão na aba **Actions** do GitHub.

> **Nota:** O job `build-and-test` usa um loop `for f in core/*.py; do python -m py_compile "$f"; done` para compatibilidade com runners Linux do GitHub Actions.

### Padrão de Commits (Conventional Commits)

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

## 🤝 Contribuindo

1. Faça um fork do repositório
2. Crie uma branch: `git checkout -b feature/minha-feature`
3. Commit: `git commit -m 'feat(api): adiciona endpoint X'`
4. Push: `git push origin feature/minha-feature`
5. Abra um Pull Request

Veja o guia completo em `CONTRIBUTING.md`.

## 📄 Licença

Projeto privado — uso interno.

## 📞 Suporte

Para problemas ou sugestões, abra uma issue no repositório do GitHub.

## 📊 Roadmap

Veja o plano detalhado em `CHANGELOG.md`.
