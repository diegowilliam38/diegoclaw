# Spec: 011-web-auth-and-editorial-ui

- **Story:** `011-web-auth-and-editorial-ui-story.md`
- **ADR:** `docs/ADR/ADR-010-web-auth-editorial-ui-docker.md`

## Requisitos e Critérios Binários (Pass/Fail)

1. **Controle de Acesso (`@login_required`)**
   - Usuário não autenticado acessando `/`, `/chat/`, `/knowledge/` ou `/conversations/` recebe HTTP `302` redirecionando para `/login/`.
   - **Pass/Fail:** Teste automatizado confirma `302` para anônimos e `200` para usuário autenticado.

2. **Registro, Login e Logout**
   - `POST /register/` cria `User` e autentica na sessão.
   - `POST /login/` autentica credenciais válidas; `POST /logout/` encerra sessão.
   - **Pass/Fail:** Testes automatizados validam criação de usuário, login e logout.

3. **Isolamento por Usuário**
   - `WebQueryLog` possui `user = ForeignKey(User, null=True, blank=True, on_delete=CASCADE)`.
   - `chat_view` e `dashboard_view` filtram histórico por `user=request.user`.
   - **Pass/Fail:** Teste confirma que consultas de `user_a` não aparecem no histórico de `user_b`.

4. **Docker & Regressão**
   - `Dockerfile` e `docker-compose.yml` presentes na raiz de `projects/diegoclaw/`.
   - `python web/manage.py check`, `python web/manage.py test core` e `npm run type-check` passam sem erros.
