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

```
AmTechCleaner/
├── server.py
├── requirements.txt
├── core/            # Lógica de negócio Python
├── frontend/        # Interface React + Vite
├── docs/            # Documentação
├── scripts/         # Scripts auxiliares
├── config/          # Configurações PyInstaller
└── .github/         # CI/CD, templates, CODEOWNERS
```

## Segurança

Se você descobrir uma vulnerabilidade de segurança, não abra um issue público. Entre em contato diretamente com os mantenedores.

## Licença

Projeto privado — uso interno.