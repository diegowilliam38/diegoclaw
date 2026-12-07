# Documento Oficial de Entrega — INF0411 (UFG)

**Instituição:** Universidade Federal de Goiás (UFG) — Instituto de Informática (INF)  
**Curso:** Especialização em Sistemas e Agentes Inteligentes (Turma 2026.2)  
**Disciplina:** `INF0411` — Framework de Desenvolvimento Web para Consumo de Modelos Treinados de Inteligência Artificial  
**Discente:** Diego William Pereira dos Santos  
**Prazo de Entrega (SIGAA):** 31/01/2027 às 23h59  
**Repositório GitHub:** https://github.com/diegowilliam38/diegoclaw  

---

## 1. Resumo Executivo

Este trabalho estende o projeto **DiegoClaw** — desenvolvido inicialmente como agente pessoal autônomo na disciplina de Engenharia de Prompts (`EPROMPT`) — acoplando um **Portal Web em Django 5.2** (`web/`) para consumo direto de múltiplos modelos treinados de Inteligência Artificial via navegador, consolidando a construção incremental rumo ao **Projeto Aplicado (PA)**.

O portal integra em uma interface web única:
1. **Modelos de Linguagem (LLMs):** OpenAI `gpt-4o-mini` (primário) com fallback automático para `deepseek-chat`.
2. **Modelo de Embeddings & Busca Vetorial (RAG):** OpenAI `text-embedding-3-small` consultando a base vetorial **ChromaDB** (`diegoclaw_knowledge`, **25.545 chunks** de 93 obras técnicas).
3. **Modelos de Áudio Bidirecional:** OpenAI `whisper-1` (Speech-to-Text) e Microsoft `Edge-TTS` (`pt-BR-FranciscaNeural`) com fallback para OpenAI `tts-1` (Text-to-Speech).

---

## 2. Arquitetura da Solução Django

### 2.1 Isolamento de Bancos de Dados (`BotDatabaseRouter`)
- **`data/django.sqlite` (`default`):** gerencia autenticação (`/admin/`), sessões e a tabela `WebQueryLog` (métricas de latência, modelo utilizado, cobertura RAG e fontes citadas).
- **`data/db.sqlite` (`bot_db`):** banco legado do bot Telegram (`@libsql/client`), acessado pelo Django via modelos não gerenciados (`BotConversation`, `BotMessage`, `managed = False`), com migrações bloqueadas pelo `BotDatabaseRouter`.

### 2.2 Conexão Resiliente ao ChromaDB e RAG Expert Mode
O serviço `web/core/services/rag_service.py` conecta-se ao ChromaDB tentando primeiro `HttpClient(localhost:8002)` e realizando fallback transparente para `PersistentClient` em modo local. Para evitar falha do leitor nativo HNSW no Windows em caminhos com caracteres não-ASCII (`Área de Trabalho`), o caminho local é resolvido via `os.path.relpath`.

Cada consulta classifica a cobertura vetorial em:
- **`full`** (≥ 5 evidências recuperadas),
- **`partial`** (1 a 4 evidências),
- **`blind_spot`** (0 evidências — transparência sobre lacuna).

### 2.3 Endpoints Implementados (`web/core/urls.py`)
| Rota | Função |
|---|---|
| `/` | Dashboard com métricas do ChromaDB (`25.545` chunks), 8 skills, conversas Telegram e gaps |
| `/chat/` | Chat consultivo por texto com seletor de persona (`.agents/skills/`) e opção de áudio |
| `/chat/audio/` | Upload de áudio para transcrição via `whisper-1` e consulta RAG |
| `/chat/tts/<id>/` | Síntese MP3 sob demanda da resposta via `Edge-TTS` / `tts-1` |
| `/knowledge/` | Upload de `.pdf`, `.txt` e `.docx` para ingestão no ChromaDB + lista de `knowledge/GAPS.md` |
| `/conversations/` | Inspeção somente leitura das conversas e mensagens do bot Telegram |
| `/admin/` | Painel administrativo Django protegido por autenticação |

---

## 3. Governança (SDD & ADRs) e Verificação

- **ADR-008, ADR-009 & ADR-010:** `docs/ADR/ADR-008-django-web-portal.md`, `ADR-009-web-portal-rag-fusion-observability.md` e `ADR-010-web-auth-editorial-ui-docker.md`
- **Stories & Specs:** `.agent/stories/009-*`, `010-*` e `011-*`
- **Testes Automatizados (`python web/manage.py test core`):** 18 testes unitários e de integração aprovados (autenticação, redirecionamento anônimo, isolamento por usuário, router, RAG-Fusion, fallback DeepSeek, tokens/custo, memória multi-turno, resolução de gaps e voz STT/TTS).
- **Containerização:** `Dockerfile` e `docker-compose.yml` para execução reproduzível.
- **Roteiro de Vídeo (OBS/YouTube):** `academic-submission-ufg/inf0411-django/ROTEIRO_GRAVACAO_VIDEO_INF0411.md`.
- **Regressão TypeScript (`npm run type-check`):** 0 erros no core do bot Telegram.
