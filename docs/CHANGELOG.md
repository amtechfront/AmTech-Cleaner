# Changelog - AmTech Cleaner

Todas as mudanças notáveis neste projeto serão documentadas neste arquivo.

O formato é baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.0.0/),
e este projeto adota o [Versionamento Semântico](https://semver.org/lang/pt-BR/).

## [2.0.1] - 29/11/2026

### Adicionado
- `app/models/secret.py`: model `Secret` com coluna `encrypted_value` (tabela `secrets`). Nunca grava texto puro.
- `app/core/secrets.py`: serviço `set_secret()`, `get_secret()`, `delete_secret()`, `list_secret_names()`. Cifra com Fernet + Argon2id (pepper.key separado) antes de gravar no banco.
- `app/api/v1/secrets.py`: endpoints `POST/GET/DELETE /api/v1/secrets/`. A API nunca devolve o texto puro nem o valor cifrado.
- `app/schemas/secret.py`: schemas `SecretCreate`, `SecretOut`, `SecretList`, `Message` (sem expor valores).
- `app/main.py`: router de secrets registrado + model `Secret` importado para Alembic.
- Tabela `secrets` criada em `amtechcleaner.db` (no `.gitignore`, nunca commitar).
- `app/core/secrets.py` usa `core.cripto` para criptografia de segredos no banco.

### Alterado
- `core/cripto.py`: `descriptografar()` não devolve mais o texto cifrado em caso de falha (retorna `""`).
- `core/config.py`: removido fallback para `virustotal_key` em texto puro; só aceita `virustotal_key_enc` (já cifrada).
- `server.py`: `/api/vt` não aceita mais fallback de texto puro para a chave VirusTotal.
- `app/core/config.py`: `FIRST_SUPERUSER_PASSWORD` agora é `Optional[str] = None` (deve vir do `.env`); senha hardcoded `Admin@123` removida.
- `migrations/env.py`: model `Secret` registrado para o Alembic detectar a tabela.
- `.gitignore`: adicionado `amtechcleaner.db`.
- `app/core/config.py`: adicionadas variáveis `AMTECH_CHAVE_MESTRE`, `AMTECH_CHAVE_SESSION`, `HOST`, `PORT` para compatibilidade com `.env`.

### Segurança
- Remoção completa de fallback para texto puro em qualquer chave sensível.
- `descriptografar()` não vaza texto cifrado em caso de falha de decriptação.
- Nenhuma senha hardcoded no código fonte.
- Todos os segredos no banco são cifrados antes de qualquer INSERT/UPDATE.

## [2.0.0] - 29/11/2026

### Adicionado
- Novo `Avatar.jsx` reescrito: SVG direto, ids únicos, animação em CSS, olho que segue o mouse, arco que gira quando o app está trabalhando, brilho na cor do estado
- Novo `Assistente.jsx`: botão do avatar dentro do slot da marca, modo ajuda ligado/desligado com ponto verde e balão explicativo
- Novos ícones SVG: `sol`, `lua`, `fechar` em `src/icons.jsx`
- Badge de alertas não lidos na aba "Visão geral" (corrigido de "inicio" para "visao")
- Título da aba dinâmico (document.title muda conforme a seção)
- Aviso de falhas na verificação completa (aviso vermelho quando parte falha)
- Tema claro com contraste aprimorado (cores de status, texto, botões legíveis)
- Foco visível para navegação por teclado (:focus-visible)
- Esqueleto de carregamento (skeleton) para métricas enquanto dados não chegam
- Faixa de cor nos cartões de status (borda esquerda: ok/atencao/critico)
- Variáveis CSS `--on-ac` e `--sombra-btn` para texto sobre gradiente de destaque
- Animações reduzidas para `prefers-reduced-motion: reduce`
- Arquivo `.env` com `AMTECH_CHAVE_MESTRE` e `AMTECH_CHAVE_SESSION` (no `.gitignore`)
- Novas chaves `mestre.key`, `session.key` e `pepper.key` geradas (backup em `chaves_backup_2026-11-29/`)
- **Criptografia migrada de Fernet puro para Argon2id + salt + pepper + Fernet**: a chave mestre é derivada via Argon2id (KDF) e usada com Fernet para cifrar/descifrar dados sensíveis

### Alterado
- `src/App.jsx`: `nav` com `aria-label`, botões com `aria-current`, tema toggle usa `Icone` sol/lua, `div.pagina` com animação de troca de aba, `document.title` dinâmico
- `src/ui.jsx`: `Metrica` aceita prop `unidade`, `Anel` e `Grafico` com `role="img"` e `aria-label`, grade do gráfico via classe CSS `graf-grade`
- `src/abas/Visao.jsx`: métricas com esqueleto de carregamento, `Rede (download)` com unidade `KB/s`, `fmtUptime` para servidor, proteção contra `statusServ.cpu` não numérico, acento em "Versão"/"Não"
- `src/styles.css`: tema claro/escuro revisado, `.nav` com scroll no mobile, `.slot-lat` e `.av-btn` alinhados, `.card:hover` sem box-shadow pesado, `.spin` com `color-mix`, refinamentos v2.1 (avatar, foco, transições, carregando, cartões, avisos, gráficos, celular)
- `src/package.json`: `@vitejs/plugin-react` ^4.3.0, `vite` ^6.0.0, `vitest` ^4.1.12 (estáveis e compatíveis com Node 24)
- `frontend/package-lock.json`: removido antes do `npm install --legacy-peer-deps` (versões incompatíveis com Vite 8)
- `requirements.txt`: linha 1 corrompida (`car# ===== Core =====`) corrigida para `# ===== Core =====`
- `core/varredura.py`: `subprocess.run(["schtasks", ...])` com `timeout=10` e captura de `subprocess.TimeoutExpired` (evitava travamento indefinido da varredura completa); `amostra_seg` reduzido de 6s para 2s
- `core/manutencao.py`: removido `global ATIVO` inútil em `_executar()`
- `server.py`: removidos imports sem uso `signal` (linha 400) e `json` (linha 979)
- `config/AmTechCleaner.spec`: `pathex` corrigido para `".."` (encontra `server.py` na raiz); criado `AmTechCleaner_root.spec` na raiz com caminhos corretos e `uac_admin=True`
- `.gitignore`: adicionado `.env`

### Removido
- `frontend/src/abas/Inicio.jsx` (não importado por ninguém)
- `frontend/src/orbita.js` (importado apenas por `Inicio.jsx`)
- `frontend/src/slots.js` MANTIDO (ainda importado por `Assistente.jsx`)

### Corrigido
- Travamento do `/api/scan` (e `/api/saude`, `/api/seguranca`) causado por `schtasks` sem timeout
- Linha corrompida no `requirements.txt` que impedia `pip install -r requirements.txt`
- Imports sem uso detectados pelo `pyflakes` em `server.py` e `core/manutencao.py`
- ESLint sem arquivo de configuração (pré-existente; não há `.eslintrc` no projeto)
- Nenhum arquivo de teste no projeto (vitest roda mas não encontra testes)

### Segurança
- `mestre.key`, `session.key` e `pepper.key` regenerados; backup dos originais mantido
- **Criptografia: Fernet puro substituído por Argon2id + salt + pepper + Fernet** — a chave mestre é derivada via Argon2id e usada com Fernet; sem o `pepper.key` não é possível descriptografar nada
- `.env` adicionado ao `.gitignore` para não versionar chaves
- `mestre.key`, `session.key` e `pepper.key` com permissão 600

## [1.0.0] - 28/11/2026

### Adicionado
- Versão inicial do AmTech Cleaner
- Servidor Flask com API REST
- Interface React + Vite
- Varredura de ameaças (processos, rede, inicialização do Windows, assinatura digital, VirusTotal)
- Saúde do hardware (discos, memória, CPU/GPU, sensores)
- Segurança do Windows (Defender, firewall, UAC, RDP, SMBv1)
- Limpeza de arquivos temporários
- Quarentena de arquivos suspeitos
- Manutenção do Windows (DNS, IP, SFC, DISM, CHKDSK, winget, Windows Update, MRT, Defender)
- Chatbot interno baseado em documentação
- Histórico de amostras, métricas, varreduras, alertas
- Autenticação (token de sessão + CSRF)
- Auditoria de ações
- Rate limiting por IP
- Avatar do AmTechBot
- Dark/Light mode
- Executável Windows via PyInstaller com UAC admin

## [0.1.0] - Planejado (Roadmap)

### Implementações Futuras (Próximas Versões)

#### v2.1.0 - Autenticação e Usuários
- [ ] Sistema de cadastro de usuários
- [ ] Login com email/senha
- [ ] Recuperação de senha via email
- [ ] Autenticação de dois fatores (2FA)
- [ ] Perfil de usuário com preferências

#### v2.2.0 - Banco de Dados Completo
- [ ] Migração para PostgreSQL em produção
- [ ] SQLAlchemy como ORM
- [ ] Alembic para migrações de banco
- [ ] Modelo de usuário completo (perfil, roles, permissões)
- [ ] Histórico de varreduras por usuário
- [ ] Dashboards personalizáveis

#### v2.3.0 - Monitoramento em Tempo Real
- [ ] WebSocket para atualizações ao vivo
- [ ] Notificações push no navegador
- [ ] Alertas por email e Discord/Slack
- [ ] Monitoramento de múltiplos computadores (agente central)

#### v3.0.0 - API Pública e Ecossistema
- [ ] API v2 com versionamento
- [ ] SDK Python para integração
- [ ] Webhooks para automação
- [ ] Marketplace de plugins
- [ ] Integração com SIEM (Splunk, ELK, etc.)

### Ferramentas Profissionais (planejado para o futuro)

| Camada | Ferramenta | Justificativa |
|--------|-----------|---------------|
| Backend | FastAPI + Python 3.14 | Async, tipo estático, documentação automática |
| Frontend | React + TypeScript + Vite | Tipo estático, build rápido, ecossistema vasto |
| Banco | PostgreSQL 16 | Relacional, ACID, ecossistema maduro |
| ORM | SQLAlchemy 2.0 | Mapeamento objeto-relacional robusto |
| Migrações | Alembic | Versionamento de schema |
| Autenticação | JWT + Refresh Tokens | Stateless, escalável |
| Hash de senha | bcrypt | Seguro, amplamente auditado |
| Testes | pytest + vitest | Cobertura de backend e frontend |
| Container | Docker + Docker Compose | Reprodutibilidade de ambiente |
| CI/CD | GitHub Actions | Integração com repositório |
| Segurança | pip-audit, npm audit | Detecção de vulnerabilidades |
| Documentação | OpenAPI/Swagger | Documentação automática da API |
| Logs | Structlog + Loki | Logs estruturados |
| Métricas | Prometheus + Grafana | Observabilidade |
