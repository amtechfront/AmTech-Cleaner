================================================================================
REVISAO DE CODIGO - AMTECH CLEANER
================================================================================
Projeto: C:\Users\Menao\Desktop\Workspace\AmTechCleaner
Python: 3.14.2 | Windows 10/11 | Flask + React + PyInstaller
Versao: 1.0 (producao)

================================================================================
1. ESTRUTURA FINAL DO PROJETO
================================================================================

AmTechCleaner/
├── AmTechCleaner.manifest        # Manifesto UAC (requireAdministrator)
├── AmTechCleaner.spec            # Spec PyInstaller (build C:)
├── AmTechCleaner_D.spec          # Spec PyInstaller (build D:, distpath externo)
├── build.bat                     # Script de build do executavel
├── iniciar.bat                   # Execucao em desenvolvimento
├── requirements.txt              # flask, psutil, pyinstaller, cryptography
├── .gitignore                    # Ignora cache, build, dist, banco, config, *.key
├── REVISAO_CODIGO.md             # Este arquivo
├── REVISAO_SEGURANCA.md          # Revisao de seguranca
├── server.py                     # Ponto de entrada Flask (API + interface)
├── assets/icone.ico              # Icone do aplicativo
├── historico.db                  # Banco SQLite (gerado em tempo de execucao)
├── config.json                   # Configuracoes (gerado em tempo de execucao)
├── core/                         # Pacote com toda a logica de negocio
│   ├── __init__.py               # Exporta todos os submódulos
│   ├── __main__.py               # Permite `python -m core`
│   ├── auditoria.py              # Logs de seguranca (quem executou o que)
│   ├── auth.py                   # Token de sessao + CSRF (padrao AmTechBot)
│   ├── caminhos.py               # Pastas do programa
│   ├── config.py                 # Configuracoes em config.json (chaves cifradas)
│   ├── cripto.py                 # Criptografia Fernet (dados sensiveis)
│   ├── db.py                     # Banco SQLite (WAL mode)
│   ├── limpeza.py                # Limpeza de temporarios (2 etapas, IDADE_MIN cfg)
│   ├── correcoes.py              # Corrigicoes automaticas Windows
│   ├── quarentena.py             # Isolar/restaurar/excluir (validacao de caminho)
│   ├── saude.py                  # Verificacao de hardware
│   ├── seguranca.py              # Seguranca Windows
│   ├── varredura.py              # Varredura de ameacas + VirusTotal
│   └── manutencao.py             # Tarefas Windows (timeout, callback explicito)
├── frontend/                     # Frontend React
│   ├── src/
│   │   ├── App.jsx               # Layout principal + toggle de tema
│   │   ├── api.js                # Cliente API (auth, CSRF, retry 401/403/429)
│   │   ├── styles.css            # Dark mode + light mode (variaveis CSS)
│   │   ├── hooks.js              # useVivo, useAlertas
│   │   ├── ui.jsx                # Componentes reutilizaveis
│   │   ├── icons.jsx             # Ícones SVG (inclui sol, lua, fechar)
│   │   ├── Avatar.jsx            # Avatar do assistente (olho segue mouse, arco gira)
│   │   ├── Assistente.jsx        # Avatar assistente + modo ajuda (usa slots.js)
│   │   ├── abas/                 # 10 abas (visao, seguranca, hardware... sem inicio)
│   │   ├── slots.js              # Registro de slots (mantido, usado por Assistente.jsx)
│   │   └── ...                   # (Inicio.jsx e orbita.js removidos: não importados)
│   ├── dist/                     # Build compilado (gerado pelo npm run build)
│   ├── package.json
│   └── vite.config.js
└── dist/AmTechCleaner.exe        # Executavel gerado (no D: em producao)

================================================================================
2. MODULARIZACAO REALIZADA
================================================================================

Antes: 11 modulos Python soltos na raiz com imports diretos.
Depois: pacote core/ com 12 modulos e server.py como camada Flask.

Modulos do core/:
  auditoria.py    - Logs de seguranca (arquivo + SQLite)
  auth.py         - Token de sessao + protecao CSRF
  caminhos.py     - Pastas do programa (recursos, dados, empacotado)
  config.py       - Configuracoes (chave VT cifrada, idade_min_horas)
  cripto.py       - Criptografia Fernet (AES-128 + HMAC-SHA256)
  db.py           - Banco SQLite (historico, alertas, metricas, WAL mode)
  limpeza.py      - Limpeza de temporarios (2 etapas: confirm token)
  correcoes.py    - Corrigicoes automaticas (Defender, firewall, UAC, etc.)
  quarentena.py   - Isolar/restaurar/excluir arquivos suspeitos
  saude.py        - Verificacao de hardware (discos, RAM, CPU, GPU, sensores)
  seguranca.py    - Seguranca Windows (Defender, firewall, UAC, RDP, SMBv1)
  varredura.py    - Varredura de ameacas + VirusTotal + acoes sobre achados
  manutencao.py   - Tarefas de manutencao Windows em segundo plano

Wrappers na raiz: REMOVIDOS. Apenas server.py permanece na raiz.

Verificacao: py_compile passou em todos os 14 arquivos Python.

================================================================================
3. MELHORIAS DE LAYOUT E INTERFACE
================================================================================

3.1 Sistema de temas (dark / light)
- styles.css reescrito com variaveis CSS para ambos os temas
- [data-tema="claro"] inverte cores de fundo, texto, botoes, cards, tabelas
- Deteccao automatica da preferencia do SO (prefers-color-scheme: light)
- Persistencia no localStorage (amtech_tema)
- Toggle de tema no rodapé lateral (App.jsx)

3.2 Componentes atualizados
- Cards com hover effect e transicoes suaves
- Botoes com estados visuais (hover, active, disabled)
- Tabelas com zebra-striping sutil
- Tags de status com cores adaptadas ao tema
- Modal com backdrop blur e animacoes
- Painel em órbita (hub) com cores adaptadas ao tema
- Layout responsivo (mobile < 900px)

3.3 Frontend API (api.js)
- obterSessionToken() - busca token de sessao
- obterCsrfToken() - renova token CSRF
- obterConfirmToken() - token de confirmacao para limpeza
- Retry automatico em 401 (renova sessao) e 403 (renova CSRF)
- Tratamento de 429 (rate limiting)

================================================================================
4. CORRECOES DE CODIGO APLICADAS
================================================================================

4.1 db.py - WAL mode
  - PRAGMA journal_mode=WAL e synchronous=NORMAL em _rodar()
  - Melhor concorrencia leitura/escrita

4.2 config.py - Chave VT cifrada + IDADE_MIN configuravel
  - virustotal_key_enc armazena chave cifrada com Fernet
  - idade_min_horas (padrão 24h, valido 1-720h)

4.3 limpeza.py - Duas etapas + IDADE_MIN dinamico
  - _gerar_token_confirmacao() + executar_confirmado(token)
  - _idade_min_segundos() le do config.json

4.4 manutencao.py - Timeout + callback explicito
  - _executar() mata processo se exceder timeout configurado
  - definir_ao_terminar() substitui monkey-patch AO_TERMINAR

4.5 varredura.py - Thread safety
  - _ultimos_lock protege ULTIMOS entre threads
  - obter_ultimo(chave) para acesso thread-safe

4.6 quarentena.py - Anti path traversal
  - _caminho_seguro() valida caminho antes de restaurar
  - Bloqueia C:\Windows, Program Files, etc.

4.7 server.py - Seguranca e estabilidade
  - Auth (X-Session-Token) em endpoints mutantes
  - CSRF (body + header X-CSRFToken)
  - Rate limiting (30 req/IP/60s)
  - Origin/Referer verificacao
  - Graceful shutdown (_enquanto_roda flag)
  - Cabecalhos de seguranca HTTP
  - Auditoria em todos os endpoints mutantes
  - Cache de dados_vivos() (TTL 2s)

4.8 Correcoes da sessao de atualizacao (29/11/2026)
  - varredura.py: subprocess.run(["schtasks", ...]) com timeout=10
    + captura de subprocess.TimeoutExpired (evitava travamento indefinido do /api/scan)
  - varredura.py: amostra_seg reduzido de 6s para 2s (varredura mais rapida)
  - requirements.txt: linha 1 corrompida (`car# ===== Core =====`) corrigida
  - server.py: removido import sem uso `signal` (linha 400) e `json` (linha 979)
  - core/manutencao.py: removido `global ATIVO` inutile em _executar()
  - config/AmTechCleaner.spec: pathex corrigido para ".."; criado AmTechCleaner_root.spec na raiz
  - Mestre.key e session.key regeneradas; .env criado com AMTECH_CHAVE_MESTRE e AMTECH_CHAVE_SESSION
  - .env adicionado ao .gitignore

================================================================================
5. COMO BUILDAR E EXECUTAR
================================================================================

Desenvolvimento:
  iniciar.bat

Producao (executavel):
  py -m pip install -r requirements.txt
  cd frontend && npm install && npm run build && cd ..
  py -m PyInstaller --noconfirm --clean AmTechCleaner_D.spec
  Executavel em: D:\AmTechCleaner_build\AmTechCleaner.exe

Manual (terminal):
  py -m pip install -r requirements.txt
  cd frontend && npm install && npm run build && cd ..
  py server.py

================================================================================
FIM DA REVISAO DE CODIGO
================================================================================
