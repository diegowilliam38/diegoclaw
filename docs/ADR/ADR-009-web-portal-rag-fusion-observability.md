# ADR-009: RAG-Fusion, Observabilidade de Tokens, Memória Multi-Turno e Gestão de Gaps no Portal Web

- **Status:** Accepted
- **Data:** 2026-12-02
- **Autor:** Diego William
- **Relacionado:** `ADR-008-django-web-portal.md`, `STORY-010`

---

## 1. Contexto

Após a entrega inicial do Portal Web Django (`ADR-008`), identificamos quatro melhorias de alto impacto para a avaliação de `INF0411` e preparação para a disciplina `API`:
1. **RAG-Fusion + Explicabilidade:** a busca vetorial única pode perder sinônimos; expandir em 3 variações e exibir os trechos citados aumenta precisão e transparência.
2. **Observabilidade de Tokens & Custo:** registrar `prompt_tokens`, `completion_tokens` e `estimated_cost_usd` por consulta em `WebQueryLog`.
3. **Memória Multi-Turno na Sessão Web:** permitir perguntas de acompanhamento usando o histórico recente da sessão (`session_key`).
4. **Gestão Ativa de Gaps:** permitir marcar lacunas pendentes de `knowledge/GAPS.md` como resolvidas pela interface `/knowledge/`.

---

## 2. Decisões

1. **RAG-Fusion com Fallback Seguro:**
   - `rag_service.expand_queries(question)` gera até 3 variações via `gpt-4o-mini` (com fallback silencioso para `[question]` caso falhe ou sem chave), consulta o ChromaDB e deduplica chunks pelo hash do texto.
2. **Cálculo de Custo Estimado:**
   - Captura `response.usage.prompt_tokens` e `completion_tokens` nas chamadas OpenAI/DeepSeek e calcula `estimated_cost_usd` com base nas tarifas de referência de `gpt-4o-mini` / `deepseek-chat`.
3. **Memória Multi-Turno via `session_key`:**
   - `WebQueryLog` passa a armazenar `session_key` (chave da sessão Django) e `evidences_json` (trechos recuperados). As últimas 4 interações da sessão são injetadas como contexto conversacional em `ask_diegoclaw(..., history=...)`.
4. **Gestão de Gaps em `knowledge/GAPS.md`:**
   - `gaps_service.resolve_gap(topic, book_name)` move a entrada da tabela `## Gaps Pendentes` para `## Gaps Resolvidos (obras adicionadas)`.
