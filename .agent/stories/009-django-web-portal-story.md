# Story: 009-django-web-portal

## 1. Visão Geral
**Como** Tech Lead do DiegoClaw e discente da Pós-Graduação UFG (`INF0411`),
**Eu quero** integrar um Portal Web em Django (`web/`) conectado aos modelos de IA (LLM, Embeddings, Whisper STT, Edge-TTS) e ao ChromaDB do DiegoClaw,
**Para que** seja possível consultar o agente via navegador (texto e voz), gerenciar documentos/gaps da base RAG e inspecionar o histórico do bot Telegram, atendendo ao trabalho da disciplina até `31/01/2027`.

## 2. Critérios de Aceite
- [ ] Criar `ADR-008-django-web-portal.md` e `009-django-web-portal-spec.md`.
- [ ] Isolar tabelas Django em `data/django.sqlite` mantendo `data/db.sqlite` somente leitura via `BotDatabaseRouter`.
- [ ] Implementar Chat Web com RAG Expert Mode (`full` / `partial` / `blind_spot`), seletor de persona (`.agents/skills/`), fallback OpenAI → DeepSeek e registro em `WebQueryLog`.
- [ ] Suportar entrada por áudio (STT via `whisper-1`) e saída em áudio (TTS via `edge-tts` com fallback OpenAI `tts-1`) no Chat Web.
- [ ] Implementar página de Base de Conhecimento com upload de `.pdf` / `.txt` / `.docx` para ingestão no ChromaDB e visualização de `knowledge/GAPS.md`.
- [ ] Implementar painel de Observabilidade exibindo métricas e conversas do bot Telegram (`data/db.sqlite`).
- [ ] Cobrir serviços e views principais com testes automatizados (`python web/manage.py test core`).
