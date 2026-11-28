# Changelog - AmTech Cleaner

Todas as mudanças notáveis neste projeto serão documentadas neste arquivo.

O formato é baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.0.0/),
e este projeto adota o [Versionamento Semântico](https://semver.org/lang/pt-BR/).

## [2.0.0] - Em desenvolvimento

### Adicionado
- Arquitetura profissional com separação de camadas (API, serviço, repositório)
- Sistema de autenticação de usuários com login e senha
- Banco de dados relacional (PostgreSQL/SQLite) com migrações
- Autenticação JWT (JSON Web Tokens) com refresh tokens
- Controle de acesso baseado em roles (admin, operador, leitor)
- Auditoria completa de todas as ações do usuário
- Criptografia de dados sensíveis em repouso (AES-256)
- Rate limiting por usuário e endpoint
- API REST versionada (/api/v1/, /api/v2/)
- Documentação automática da API (OpenAPI/Swagger)
- Testes automatizados (pytest para backend, vitest para frontend)
- Docker e Docker Compose para ambiente de desenvolvimento e produção
- CI/CD completo com GitHub Actions (lint, teste, segurança, build, deploy)
- Dependabot para atualizações de dependências
- Codeowners para responsabilização por áreas de código
- Templates de Pull Request e Issues

### Alterado
- Backend refatorado de Flask monolítico para camadas separadas
- Frontend refatorado com TypeScript e estado global (Zustand/Redux)
- Banco de dados SQLite simples substituído por schema relacional completo
- Autenticação baseada em token de sessão simples migrada para JWT + refresh tokens
- Varredura de ameaças com detecção em tempo real via WebSocket
- Notificações push via Web Push API

### Removido
- Autenticação por token de sessão único (substituída por JWT)
- Banco de dados único SQLite sem migrações

### Depreciado
- Endpoints da API v1 (serão removidos na v3.0.0)

### Corrigido
- Endpoint CSRF que impedia funcionamento do chatbot
- Avatar do AmTechBot que não carregava (imagem PNG inexistente)
- Cores do light mode que estavam estranhas

### Segurança
- Hash de senhas com bcrypt (custo 12)
- Tokens JWT com expiração curta (15 min) + refresh tokens (7 dias)
- CSRF protection em todos os endpoints mutantes
- Validação de entrada com Pydantic/Zod
- Proteção contra SQL injection, XSS, CSRF
- Headers de segurança (HSTS, CSP, X-Frame-Options, etc.)
- Auditoria de todas as autenticações e ações privilegiadas

## [1.0.0] - 28/11/2026

### Adicionado
- Versão inicial do AmTech Cleaner
- Servidor Flask com API REST
- Interface React + Vite
- Varredura de ameaças (processos, rede, inicialização, assinatura digital, VirusTotal)
- Saúde do hardware (discos, memória, CPU/GPU, sensores)
- Segurança do Windows (Defender, firewall, UAC, RDP, SMBv1)
- Limpeza de arquivos temporários
- Quarentena de arquivos suspeitos
- Manutenção do Windows (DNS, IP, SFC, DISM, CHKDSK, winget, MRT, etc.)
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

### Arquitetura Alvo (v2.0.0+)

```
┌─────────────────────────────────────────────────────────────┐
│                    Frontend (React + TypeScript)            │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────┐    │
│  │   Login     │  │   Dashboard │  │  Configurações  │    │
│  └─────────────┘  └─────────────┘  └─────────────────┘    │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                 API Gateway (FastAPI/Flask)                 │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────┐    │
│  │  Auth (JWT) │  │   Varredura │  │   Manutenção    │    │
│  └─────────────┘  └─────────────┘  └─────────────────┘    │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│              Camada de Serviço + Repositório                │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────┐    │
│  │   Usuários  │  │  Varreduras │  │   Alertas       │    │
│  └─────────────┘  └─────────────┘  └─────────────────┘    │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    Banco de Dados (PostgreSQL)              │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────┐    │
│  │   users     │  │   scans     │  │    alerts       │    │
│  │   roles     │  │   findings  │  │    audit_log    │    │
│  └─────────────┘  └─────────────┘  └─────────────────┘    │
└─────────────────────────────────────────────────────────────┘
```

### Ferramentas Profissionais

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
