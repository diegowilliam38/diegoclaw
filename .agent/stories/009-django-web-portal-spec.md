# Spec: 009-django-web-portal

- **Story:** `009-django-web-portal-story.md`
- **ADR:** `docs/ADR/ADR-008-django-web-portal.md`
- **Stack:** Python 3.13, Django 5.1+, ChromaDB 1.5+, OpenAI SDK, Edge-TTS

## Requisitos Funcionais e Critérios Binários (Pass/Fail)

1. **Isolamento de Banco de Dados**
   - `settings.DATABASES['default']` aponta para `data/django.sqlite`.
   - `settings.DATABASES['bot_db']` aponta para `data/db.sqlite`.
   - `BotDatabaseRouter.allow_migrate('bot_db', ...)` retorna `False`.
   - **Pass/Fail:** `python web/manage.py migrate` cria tabelas apenas em `django.sqlite` sem alterar `db.sqlite`.

2. **RAG Expert Mode & LLM Fallback**
   - `rag_service.compute_coverage(count)` retorna `'blind_spot'` para `0`, `'partial'` para `1..4` e `'full'` para `>= 5`.
   - `rag_service.ask_diegoclaw(...)` tenta OpenAI (`gpt-4o-mini`) e, em caso de erro, aciona DeepSeek (`deepseek-chat`) se `DEEPSEEK_API_KEY` estiver configurada.
   - **Pass/Fail:** Testes unitários validam os 3 níveis de cobertura e o fallback sem chamadas externas reais.

3. **Voz Bidirecional Web (STT + TTS)**
   - Upload/gravação de áudio em `/chat/audio/` transcreve via `whisper-1` e retorna texto + resposta sintetizada em MP3 (`edge-tts` `pt-BR-FranciscaNeural`, com fallback OpenAI `tts-1`).
   - **Pass/Fail:** Endpoint `/chat/audio/` e `/chat/tts/<id>/` respondem corretamente com mocks nos testes automatizados.

4. **Ingestão e Gaps**
   - Upload de `.txt`, `.pdf` ou `.docx` em `/knowledge/` salva em `knowledge/` e indexa chunks na collection `diegoclaw_knowledge`.
   - `gaps_service.load_gaps()` extrai linhas da tabela `## Gaps Pendentes` de `knowledge/GAPS.md`.
   - **Pass/Fail:** `gaps_service` retorna lista estruturada e upload `.txt` indexa chunks no ChromaDB.

5. **Qualidade & Regressão**
   - `python web/manage.py check` passa sem erros.
   - `python web/manage.py test core` passa com 100% dos testes verdes.
   - `npm run type-check` continua passando com zero erros no bot TypeScript.
