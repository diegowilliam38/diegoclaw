# Spec: 010-web-portal-enhancements

- **Story:** `010-web-portal-enhancements-story.md`
- **ADR:** `docs/ADR/ADR-009-web-portal-rag-fusion-observability.md`

## Requisitos e Critérios Binários (Pass/Fail)

1. **Observabilidade de Tokens e Custo**
   - `WebQueryLog` possui campos `prompt_tokens`, `completion_tokens`, `estimated_cost_usd`, `session_key`, `evidences_json`.
   - `rag_service.estimate_cost(model, prompt_tokens, completion_tokens)` retorna float `>= 0.0`.
   - **Pass/Fail:** Migração `0002_*` aplica sem erros e `WebQueryLog` persiste tokens e custo.

2. **RAG-Fusion & Explicabilidade**
   - `search_knowledge_fusion(query)` consulta até 3 variações e deduplica documentos mantendo metadados (`source`, `text`).
   - `/chat/` renderiza trechos recuperados dentro de `<details>`.
   - **Pass/Fail:** Teste unitário valida deduplicação multi-query e presença de trechos na resposta.

3. **Memória Multi-Turno**
   - `ask_diegoclaw(question, skill_name, history=...)` inclui mensagens anteriores na lista `messages` enviada ao LLM.
   - **Pass/Fail:** Teste unitário confirma que o histórico da sessão é repassado ao cliente LLM.

4. **Gestão Ativa de Gaps**
   - `gaps_service.resolve_gap(topic, book_name)` remove a linha correspondente de `## Gaps Pendentes` e adiciona em `## Gaps Resolvidos`.
   - `POST /knowledge/resolve/` aciona `resolve_gap` e redireciona com mensagem de sucesso.
   - **Pass/Fail:** Teste unitário valida movimentação da linha em arquivo temporário de `GAPS.md`.
