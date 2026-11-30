# Guia de Contribuição - AmTech Cleaner

Obrigado por considerar contribuir com o AmTech Cleaner! Este documento descreve o processo para contribuir com o projeto.

## Código de Conduta

Este projeto adota o Código de Conduta do Contribuidor. Ao participar, você concorda em seguir ele.

## Como Contribuir

### 1. Faça um Fork
Faça um fork do repositório e clone localmente:

```bash
git clone https://github.com/amtechfront/AmTech-Cleaner.git
cd AmTech-Cleaner
```

### 2. Crie uma Branch
Crie uma branch a partir da `main` para sua mudança:

```bash
git checkout -b feature/sua-feature
# ou
git checkout -b fix/seu-bug
# ou
git checkout -b docs/sua-documentacao
```

### 3. Siga o Padrão de Commits (Conventional Commits)

Use o formato:
```
<tipo>(<escopo>): <descrição>
```

Tipos permitidos:
- `feat`: nova funcionalidade
- `fix`: correção de bug
- `docs`: alterações apenas em documentação
- `style`: mudanças de formatação (espaços em branco, ponto e vírgula, etc.)
- `refactor`: mudança de código que não corrige bug nem adiciona funcionalidade
- `perf`: mudança de código que melhora o desempenho
- `test`: adição ou correção de testes
- `build`: mudanças que afetam o sistema de build ou dependências externas
- `ci`: mudanças nos arquivos de configuração ou scripts de CI
- `security`: correção de vulnerabilidades de segurança

Exemplos:
- `feat(api): adiciona endpoint /api/acoes`
- `fix(chat): corrige erro de CSRF no chatbot`
- `docs(readme): atualiza seção de CI/CD`
- `security(core): corrige validação de caminho na quarentena`

### 4. Execute Verificações Locais

Antes de commitar, execute:

```bash
# Verificar sintaxe Python
py -m py_compile server.py core/*.py

# Verificar vulnerabilidades
pip install pip-audit
pip audit --requirement requirements.txt

# Build do frontend
cd frontend
npm install
npm run build
cd ..
```

### 5. Faça o Commit

```bash
git add .
git commit -m "feat(api): adiciona endpoint /api/acoes"
```

### 6. Envie para o Repositório

```bash
git push origin feature/sua-feature
```

### 7. Abra um Pull Request

Acesse o repositório no GitHub e abra um Pull Request da sua branch para `main`. Preencha o template de PR.

## Processo de Revisão

1. Todo PR deve ser revisado por pelo menos 1 mantenedor
2. O CI/CD deve passar (build + pip-audit)
3. Todas as conversas no PR devem ser resolvidas antes do merge
4. Após a aprovação, o merge é feito via botão "Squash and merge"

## Estrutura do Projeto

```text
AmTechCleaner/
├── server.py                 # Servidor Flask principal (legado)
├── requirements.txt          # Dependências Python
├── .gitignore                # Arquivos ignorados pelo git
├── .env                      # Variáveis de ambiente (chaves, NÃO commitar)
├── .gitattributes            # Configuração de fim de linha
├── CHANGELOG.md              # Registro de versões e mudanças
├── MUDANCAS.md               # Mudanças da versão 2.0.0
├── AmTechCleaner_root.spec   # Spec PyInstaller (caminhos corrigidos, UAC admin)
├── config/                   # Configurações do PyInstaller (spec original)
├── core/                     # Lógica de negócio Python (Flask legado)
│   ├── auth.py               # Autenticação e CSRF
│   ├── caminhos.py           # Pastas do programa
│   ├── config.py             # Configurações (config.json, criptografia)
│   ├── cripto.py             # Fernet (chaves cifradas, derivação via Argon2id)
│   ├── db.py                 # Banco SQLite (WAL mode)
│   ├── limpeza.py            # Limpeza de temporários
│   ├── correcoes.py          # Correções rápidas (Defender, firewall, UAC...)
│   ├── quarentena.py         # Quarentena de arquivos
│   ├── saude.py              # Verificação de hardware
│   ├── seguranca.py          # Segurança do Windows
│   ├── varredura.py          # Varredura de ameaças
│   └── manutencao.py         # Manutenção do Windows
├── app/                      # Nova API v1 (FastAPI + SQLAlchemy)
│   ├── core/
│   │   ├── config.py         # Configurações (settings, SECRET_KEY, DATABASE_URL)
│   │   ├── database.py       # SQLAlchemy Async engine + sessão
│   │   ├── security.py       # Hash de senha (Argon2id), JWT (access + refresh)
│   │   └── secrets.py        # Serviço de segredos cifrados no banco
│   ├── models/
│   │   ├── user.py           # Usuários, refresh tokens, auditoria, scans
│   │   └── secret.py         # Modelo de segredos criptografados (tabela secrets)
│   ├── schemas/
│   │   ├── user.py           # Schemas de usuário, login, token
│   │   └── secret.py         # Schemas de segredos (nunca expõem valores)
│   ├── api/v1/
│   │   ├── auth.py           # Login, logout, refresh, change password
│   │   ├── users.py          # CRUD de usuários
│   │   ├── scan.py           # Registro de varreduras
│   │   ├── audit.py          # Log de auditoria
│   │   ├── system.py         # Versão, status
│   │   └── secrets.py        # Endpoints de segredos (POST/GET/DELETE)
│   └── main.py               # Ponto de entrada FastAPI + lifespan + routers
├── data/                     # historico.db (banco SQLite legado)
├── amtechcleaner.db          # Banco SQLAlchemy (NÃO commitar, no .gitignore)
├── docs/                     # Documentação (README, CHANGELOG, REVISAO_SEGURANCA, CONTRIBUTING)
├── frontend/                 # Interface React + Vite
│   ├── src/
│   │   ├── App.jsx           # Componente principal (rotas/abas)
│   │   ├── styles.css        # Estilos (dark/light mode)
│   │   ├── api.js            # Cliente da API (auth, CSRF)
│   │   ├── ui.jsx            # Componentes de UI
│   │   ├── icons.jsx         # Ícones SVG (inclui sol, lua, fechar)
│   │   ├── Avatar.jsx        # Avatar do assistente (olho segue mouse)
│   │   ├── Assistente.jsx    # Modo ajuda + avatar
│   │   ├── abas/             # 10 abas (sem Início)
│   │   ├── slots.js          # Registro de slots (mantido)
│   │   ├── dist/             # Build compilado
│   │   ├── package.json      # @vitejs/plugin-react ^4.3.0, vite ^6.0.0, vitest ^4.1.12
│   │   └── vite.config.js
├── dist/                     # Executável gerado (AmTechCleaner.exe)
├── scripts/                  # Scripts auxiliares (iniciar.bat, build.bat)
└── .github/                  # CI/CD e templates
    ├── workflows/ci.yml      # Pipeline CI/CD
    ├── dependabot.yml        # Atualizações automáticas
    ├── PULL_REQUEST_TEMPLATE.md
    ├── ISSUE_TEMPLATE/
    └── CODEOWNERS
```

## Segurança de Segredos (tabela `secrets`)

Todos os segredos (chaves de API, senhas SMTP, etc.) devem ser armazenados **cifrados** na tabela `secrets` do banco, nunca em texto puro.

- Use o serviço `app/core/secrets.py` (`set_secret`, `get_secret`, `delete_secret`, `list_secret_names`).
- Os endpoints `POST/GET/DELETE /api/v1/secrets/` nunca devolvem o texto puro nem o valor cifrado.
- A criptografia usa **Fernet + Argon2id + pepper.key** (armazenado separadamente).

## Segurança

Se você descobrir uma vulnerabilidade de segurança, não abra um issue público. Entre em contato diretamente com os mantenedores.

> **Nunca commite:** `.env`, `*.key`, `amtechcleaner.db`, `config.json`, `historico.db` — todos já estão no `.gitignore`.

## Licença

Projeto privado — uso interno.