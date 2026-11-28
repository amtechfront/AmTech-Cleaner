# Pull Request Template

## Descrição
Descreva brevemente as mudanças feitas neste PR.

## Tipo de mudança
Marque as opções que se aplicam:
- [ ] Bug fix (mudança que corrige um problema)
- [ ] Nova funcionalidade (mudança que adiciona funcionalidade)
- [ ] Breaking change (mudança que pode quebrar compatibilidade)
- [ ] Documentação (alterações apenas em documentação)
- [ ] Refatoração (mudança que não corrige bug nem adiciona funcionalidade)
- [ ] Build/CI (mudanças no sistema de build ou CI/CD)
- [ ] Segurança (correção de vulnerabilidade)

## Checklist
- [ ] Meu código segue o padrão de estilo do projeto
- [ ] Executei `py -m py_compile server.py core/*.py` localmente
- [ ] Executei `npm run build` no frontend localmente
- [ ] Adicionei testes para as novas funcionalidades (quando aplicável)
- [ ] Atualizei a documentação (README, docs/, CHAT_DOCUMENTACAO.md)
- [ ] Não existem warnings de segurança no `pip audit`

## Referências
- Issue relacionada: # (se houver)
- Documentação afetada: (arquivos modificados)

## Checklist do revisor
- [ ] O código está limpo e bem documentado
- [ ] As mudanças estão alinhadas com a arquitetura do projeto
- [ ] Não há exposição de dados sensíveis (tokens, chaves, senhas)
- [ ] Os endpoints da API têm autenticação/CSRF adequados
