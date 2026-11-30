================================================================================
REVISAO DE SEGURANCA - AMTECH CLEANER
================================================================================
Projeto: C:\Users\Menao\Desktop\Workspace\AmTechCleaner
Escudo: Todos os arquivos em core/ + server.py + frontend
Python: 3.14.2 | Windows 10/11 | Flask + React
Base de seguranca: AmTechBot (Fernet, CSRF token, admin panel)
Versao: 1.0 (producao)

================================================================================
RESUMO EXECUTIVO
================================================================================

O AmTech Cleaner e um utilitario de sistema local (localhost:5050) que executa
acoes privilegiadas no Windows (administrador). A superficie de ataque e limitada
ao localhost, mas o impacto de qualquer falha e alto porque o programa roda com
direitos de administrador e executa comandos do sistema.

Classificacao geral de risco: ALTO (por design, executa como administrador)
Nivel de seguranca implementado: AVANCADO (apos todas as correcoes)

Correcoes implementadas (baseado no padrao AmTechBot):
- Criptografia Argon2id + salt + pepper + Fernet para dados sensiveis (chave VirusTotal, token de sessao)
- Token de sessao obrigatorio em requisicoes mutantes
- CSRF protection (token no body + header X-CSRFToken)
- Rate limiting simples por IP (30 req/60s)
- Verificacao de Origin/Referer em requisicoes mutantes
- Graceful shutdown (sem os._exit(0))
- Validacao de caminho na restauracao de quarentena
- ULTIMOS protegido por lock entre threads
- WAL mode no SQLite
- Cabecalhos de seguranca HTTP
- Auditoria de seguranca (arquivo + SQLite)
- Frontend com renovacao automatica de tokens e retry 401/403/429
- **Tabela secrets no banco SQLAlchemy com encrypted_value (Fernet + Argon2id + pepper.key) - segredos nunca em texto puro**
- **Servico app/core/secrets.py (set/get/delete/list_secret_names) - cifragem antes de gravar no DB**
- **Endpoints /api/v1/secrets/ (POST/GET/DELETE) - API nunca devolve texto puro nem cifrado**
- **Remocao de fallback para texto puro em core/config.py e server.py (/api/vt)**
- **descriptografar() nao devolve texto cifrado em caso de falha (retorna "")**
- **Remocao de senha hardcoded Admin@123 em app/core/config.py**

================================================================================
1. CONTROLE DE ACESSO E AUTENTICACAO
================================================================================

1.1 Token de sessao (implementado)
-----------------------------------
- core/auth.py: gera um token de sessao na primeira executacao, armazenado
  criptografado em session.key (permissao 600).
- server.py: endpoints mutantes (POST/PUT/DELETE) exigem header X-Session-Token
  ou campo session_token no body.
- GETs em endpoints de leitura (scan, saude, seguranca, rede, alertas, historico,
  config, quarentena, manutencao, limpeza) nao exigem auth (apenas localhost).
- Endpoint /api/session/token devolve o token para o cliente armazenar localmente.
- frontend/src/api.js: obtem e armazena o token, renova automaticamente em 401.

1.2 Validacao de Host
---------------------
- HOSTS_OK contem somente localhost:5050 e 127.0.0.1:5050.
- localhost:5173 (dev) removido em producao.

Recomendacao pendente:
  Adicionar verificacao de Origin/Referer header para requisicoes mutantes (ja implementado).

================================================================================
2. PROTECAO CSRF (implementado)
================================================================================

- core/auth.py: gerar_csrf() cria token aleatorio; validar_csrf() exige que o
  token no body (csrf_token) coincida com o header X-CSRFToken e nao esteja
  expirado (TTL 30 min).
- server.py: _requer_csrf() aplicado a todos os endpoints mutantes (POST).
- Endpoint /api/csrf devolve um novo token CSRF.
- frontend/src/api.js: injeta csrf_token automaticamente no body de POSTs e
  renova em caso de 403.

================================================================================
3. RATE LIMITING (implementado)
================================================================================

- server.py: _rate_limite_ok() limita a 30 requisicoes por IP por janela de 60s.
- Resposta 429 (Muitas requisicoes) quando excedido.
- frontend/src/api.js: trata 429 com mensagem amigavel.

================================================================================
4. VERIFICACAO DE ORIGEM (implementado)
================================================================================

- server.py: _requer_origem() verifica header Origin/Referer em requisicoes
  mutantes. Permite apenas http://127.0.0.1:5050 e http://localhost:5050.
- Bloqueia requisicoes de origem desconhecida (CSRF de navegador).

================================================================================
5. CRIPTOGRAFIA DE DADOS SENSIVEIS (implementado)
================================================================================

5.1 Chave VirusTotal criptografada (Argon2id + Fernet)
-------------------------------------------------------
- core/cripto.py: criptografia simetrica autenticada (Fernet/AES-128 CBC + HMAC-SHA256)
  com a chave mestre derivada via Argon2id (KDF) a partir de pepper + salt.
- core/cripto.py: pepper secreto armazenado em core/pepper.key (permissao 600).
  Salt aleatorio gerado por operacao e armazenado junto aos dados cifrados.
- core/config.py: virustotal_key_enc armazena a chave criptografada. A chave pura
  nao e mais gravada em disco. publica() nao expoe a chave ao navegador.

5.2 Token de sessao cifrado
---------------------------
- core/auth.py: token de sessao armazenado cifrado em session.key (permissao 600)
  usando a mesma derivacao Argon2id + pepper + salt + Fernet.

5.3 Banco SQLite
----------------
- db.py: historico.db em texto puro, sem senha. Uso correto de parametros ? (sem
  SQL injection). WAL mode habilitado para melhor concorrencia.
- Pendente: SQLCipher para criptografar o banco.

5.4 Segredos no Banco de Dados (implementado)
---------------------------------------------
- app/models/secret.py: model Secret com coluna encrypted_value. Nunca grava
  texto puro; todos os segredos são cifrados antes de qualquer INSERT/UPDATE.
- app/core/secrets.py: servico set_secret(), get_secret(), delete_secret(),
  list_secret_names(). Cifra com Fernet + Argon2id (pepper.key separado) antes
  de gravar no banco.
- app/api/v1/secrets.py: endpoints POST/GET/DELETE /api/v1/secrets/.
  A API nunca devolve o texto puro nem o valor cifrado.
- migrations/env.py: model Secret registrado para Alembic detectar a tabela.
- Tabela secrets criada em amtechcleaner.db (no .gitignore, nunca commitar).

================================================================================
6. EXECUCAO DE COMANDOS E PRIVILEGIOS
================================================================================

6.1 UAC / administrador
-----------------------
- O programa pede elevacao via ShellExecuteW runas (server.py).
- AmTechCleaner.manifest tem requireAdministrator.
- Todo o codigo roda como admin. Impacto alto se houver vulnerabilidade.

6.2 Graceful shutdown (implementado)
-------------------------------------
- server.py: os._exit(0) substituido por flag _enquanto_roda + timer que fecha
  o servidor de forma controlada.
- vigia() usa break em vez de os._exit(0) direto.

6.3 Encerramento de processos
------------------------------
- varredura.py: encerrar() protege contra processos do sistema (PROTEGIDOS)
  e propria PID.

6.4 Timeout em tarefas de manutencao
-------------------------------------
- manutencao.py: _executar() mata processo se exceder timeout configurado
  por tarefa.

================================================================================
7. VALIDACAO DE ENTRADA E SANITIZACAO
================================================================================

7.1 Injecao de PowerShell (parcialmente mitigado)
--------------------------------------------------
- varredura.py: assinaturas() escapa aspas simples ('' ). 
- correcoes.py: comandos hardcoded no CATALOGO. Parametro 'arg' do firewall
  validado contra PERFIS (Domain, Private, Public).

7.2 Path Traversal na restauracao (implementado)
-------------------------------------------------
- quarentena.py: _caminho_seguro() valida que o caminho original nao esta em
  C:\Windows, C:\Program Files, C:\Program Files (x86) antes de restaurar.

================================================================================
8. GERENCIAMENTO DE ESTADO E CONCORRENCIA
================================================================================

8.1 ULTIMOS protegido por lock (implementado)
----------------------------------------------
- varredura.py: _ultimos_lock protege leitura/escrita de ULTIMOS entre threads.
- Funcao obter_ultimo(chave) para acesso thread-safe.

8.2 Callback explicito (implementado)
---------------------------------------
- manutencao.py: definir_ao_terminar() substitui monkey-patch AO_TERMINAR.

================================================================================
9. SEGURANCA DE ARQUIVOS
================================================================================

9.1 Limpeza em duas etapas (implementado)
------------------------------------------
- limpeza.py: _gerar_token_confirmacao() + executar_confirmado(token).
- TTL de 5 min, uso unico.
- server.py: /api/limpeza/confirmar gera token; /api/limpeza/executar exige
  confirm_token valido.

9.2 Quarentena: move arquivo (aceitavel)
-----------------------------------------
- shutil.move e atomico no mesmo volume.

================================================================================
10. CABECALHOS DE SEGURANCA (implementado)
================================================================================

- server.py: @app.after_request adiciona:
  X-Content-Type-Options: nosniff
  X-Frame-Options: DENY
  Referrer-Policy: no-referrer
  Cache-Control: no-store, no-cache, must-revalidate, max-age=0
  Pragma: no-cache

================================================================================
11. AUDITORIA DE SEGURANCA (implementado)
================================================================================

- core/auditoria.py: registra eventos em arquivo (auditoria.log) e SQLite
  (tabela acoes).
- server.py: chamadas de auditoria em todos os endpoints mutantes:
  acao, correcao, quarentena, manutencao_executar, manutencao_cancelar,
  vt_consulta, limpeza_executar, config_atualizar, alertas_marcar_lidos, sair
- Registra: acao, detalhe, IP de origem.

================================================================================
12. SCORE DE RISCO APOS CORRECOES
================================================================================

| Categoria | Risco antes | Risco depois | Status |
|-----------|-------------|--------------|--------|
| Autenticacao | CRITICO | BAIXO | Token implementado |
| CSRF | AUSENTE | BAIXO | Token body + header implementado |
| Rate limiting | MEDIO | BAIXO | 30 req/IP/60s |
| Verificacao de origem | AUSENTE | BAIXO | Origin/Referer implementado |
| Injecao de comando | ALTO | MEDIO | Escape parcial, pendente refatoracao |
| Privilegiados | ALTO | ALTO | UAC necessario, impacto alto |
|| Dados sensiveis | MEDIO | BAIXO | Argon2id + salt + pepper + Fernet implementado ||
|| Segredos no banco | MEDIO | BAIXO | Tabela secrets com encrypted_value, cifragem antes de gravar ||
|| Race conditions | MEDIO | BAIXO | Lock em ULTIMOS ||
| Graceful shutdown | ALTO | BAIXO | Flag + timer implementado |
| Path traversal | BAIXO | BAIXO | Validacao implementada |
| SQL injection | BAIXO | BAIXO | Parametrizado + WAL mode |
| Auditoria | AUSENTE | BAIXO | Log arquivo + SQLite implementado |

================================================================================
13. PENDENTES (LONGO PRAZO)
================================================================================

 [ ] Separar interface (sem admin) do backend (com admin) via IPC
 [ ] Usar SQLite criptografado (SQLCipher) para historico.db
 [ ] Passar caminhos para PowerShell via stdin/arquivo (sem interpolacao)
 [ ] Adicionar confirmacao de usuario para encerramento de processos
 [ ] Logs de seguranca com usuario autenticado (atualmente usa "local")
 [ ] Rotacionar chaves de criptografia de segredos no banco (pepper.key) periodicamente
 [ ] Auditar acesso aos segredos armazenados na tabela secrets

================================================================================
FIM DA REVISAO DE SEGURANCA
================================================================================
