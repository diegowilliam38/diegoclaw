# ADR-008: Portal Web Django para Consumo de Modelos do DiegoClaw (INF0411)

- **Status:** Accepted
- **Data:** 2026-12-01
- **Autor:** Diego William
- **Contexto Acadêmico:** Disciplina `INF0411` — Framework de Desenvolvimento Web para Consumo de Modelos Treinados de IA (UFG, prazo `2027-01-31`).

---

## 1. Contexto e Problema

O DiegoClaw opera originalmente como um agente pessoal via Telegram (`src/` em TypeScript/Node.js), utilizando:
- **LLMs:** OpenAI `gpt-4o-mini` (primário) e `deepseek-chat` (fallback);
- **Embeddings & RAG:** `text-embedding-3-small` + ChromaDB (`diegoclaw_knowledge`);
- **Voz:** OpenAI `whisper-1` (STT) e `Edge-TTS` (`pt-BR-FranciscaNeural`);
- **Memória:** SQLite (`data/db.sqlite`) gerenciado via `@libsql/client`.

Para atender à disciplina `INF0411` e avançar na construção incremental do Projeto Aplicado (PA), é necessário expor uma interface Web em **Django** que consuma esses mesmos modelos e dados sem interferir no funcionamento do bot Telegram.

---

## 2. Decisões Arquiteturais

1. **Isolamento do Banco Django (`data/django.sqlite`):**
   - O Django utiliza `data/django.sqlite` como banco `default` (autenticação `/admin`, sessões e tabela `WebQueryLog`).
   - O banco `data/db.sqlite` do bot Telegram é conectado como alias secundário `bot_db` com modelos `managed = False` e `BotDatabaseRouter` bloqueando migrações, garantindo zero colisão de schema com `@libsql/client`.

2. **Conexão Resiliente ao ChromaDB (com Mitigação Windows Non-ASCII):**
   - O serviço RAG em `web/core/services/rag_service.py` reutiliza o mesmo padrão de `src/utils/search_rag.py`: tenta `HttpClient(localhost:8002)` e faz fallback transparente para `PersistentClient(chroma_db/)`, reutilizando também `chroma_db/embedding_cache.json`.
   - Para evitar falha do leitor HNSW em bindings nativos no Windows quando o caminho absoluto contém caracteres acentuados (ex.: `Área de Trabalho`), o caminho local é resolvido via `os.path.relpath(..., os.getcwd())`.

3. **Acesso Direto ao Portal + `/admin` Autenticado:**
   - Dashboard, Chat RAG (texto e voz), Base de Conhecimento e Histórico de Conversas ficam acessíveis diretamente para demonstração ágil, enquanto `/admin/` permanece protegido por autenticação nativa do Django.

4. **Voz Bidirecional na Web (STT + TTS):**
   - Upload/gravação de áudio no Chat Web transcrito via OpenAI `whisper-1` e resposta sintetizada em MP3 via `edge-tts` (`pt-BR-FranciscaNeural`) com fallback para OpenAI TTS (`tts-1`).

---

## 3. Consequências

- **Positivas:** Reuso integral dos 25.545 chunks já indexados no ChromaDB, zero risco de corromper o bot Telegram, e base pronta para acoplar a camada de API (`API` — próxima disciplina).
- **Negativas / Trade-offs:** Dois arquivos SQLite em `data/` (`db.sqlite` e `django.sqlite`), mitigado por separação clara de responsabilidades.
