# Story: 011-web-auth-and-editorial-ui

## 1. Visão Geral
**Como** discente da disciplina `INF0411` (Framework de Desenvolvimento Web — UFG),
**Eu quero** proteger o Portal Web Django com sistema completo de login/cadastro/logout, refinar a UI para um padrão editorial sóbrio ("sem cara de IA") e empacotar com Docker Compose,
**Para que** a aplicação demonstre segurança de acesso, multi-usuário real e acabamento profissional.

## 2. Critérios de Aceite
- [ ] Implementar rotas `/login/`, `/register/` e `/logout/` com templates limpos e validação Django.
- [ ] Proteger `/`, `/chat/`, `/chat/audio/`, `/chat/tts/<id>/`, `/chat/clear/`, `/knowledge/`, `/knowledge/resolve/` e `/conversations/` com `@login_required`.
- [ ] Adicionar `user` (`ForeignKey(User)`) em `WebQueryLog` e filtrar histórico por usuário autenticado.
- [ ] Refatorar `base.html` e views principais para UI editorial sóbria (tema claro padrão, paleta `#0f172a` + `#0f766e`, sem gradientes neon).
- [ ] Criar `Dockerfile` e `docker-compose.yml` para o portal Django.
- [ ] Atualizar testes automatizados cobrindo auth, redirecionamento anônimo e isolamento por usuário.
