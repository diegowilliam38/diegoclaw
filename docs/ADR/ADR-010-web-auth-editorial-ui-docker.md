# ADR-010: Autenticação de Usuários, UI Editorial Corporativa e Containerização Docker

- **Status:** Accepted
- **Data:** 2026-12-07
- **Autor:** Diego William
- **Relacionado:** `ADR-008`, `ADR-009`, `STORY-011`

---

## 1. Contexto

Para elevar o Portal Web Django (`INF0411`) a um nível corporativo de produção — sem estética genérica de IA e com controle de acesso real — é necessário:
1. Proteger todas as rotas operacionais (`/`, `/chat/`, `/knowledge/`, `/conversations/`) com autenticação nativa do Django (`Login`, `Cadastro` e `Logout`).
2. Associar cada `WebQueryLog` ao `User` autenticado, garantindo isolamento de histórico entre usuários.
3. Adotar uma interface editorial sóbria (fundo claro por padrão, tipografia limpa, contraste alto e ausência de gradientes neon).
4. Fornecer `Dockerfile` e `docker-compose.yml` para execução reprodutível do portal.

---

## 2. Decisões

1. **Autenticação Django (`django.contrib.auth`):**
   - Rotas públicas apenas para `/login/` e `/register/` (e `/admin/login/`).
   - Todas as views do app `core` protegidas por `@login_required(login_url='core:login')`.
   - `WebQueryLog.user` (`ForeignKey(User, null=True, blank=True, on_delete=CASCADE)`) vincula consultas ao usuário autenticado.
2. **Design System Editorial Sóbrio:**
   - Tema claro (`#f8fafc` / `#ffffff`, tinta `#0f172a`, acento único `#0f766e`) como padrão, mantendo alternância opcional para tema escuro.
3. **Containerização:**
   - `Dockerfile` baseado em `python:3.13-slim` e `docker-compose.yml` montando `data/`, `knowledge/`, `chroma_db/` e `.agents/`.
