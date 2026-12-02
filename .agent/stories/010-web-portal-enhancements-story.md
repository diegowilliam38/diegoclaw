# Story: 010-web-portal-enhancements

## 1. Visão Geral
**Como** Tech Lead do DiegoClaw e discente da Pós-Graduação UFG (`INF0411`),
**Eu quero** evoluir o Portal Web Django com RAG-Fusion + trechos citados, observabilidade de tokens/custo, memória multi-turno na sessão e resolução de gaps em `GAPS.md`,
**Para que** o portal ofereça transparência científica, continuidade conversacional e governança completa de conhecimento.

## 2. Critérios de Aceite
- [ ] Atualizar `WebQueryLog` com `session_key`, `evidences_json`, `prompt_tokens`, `completion_tokens` e `estimated_cost_usd`.
- [ ] Implementar `expand_queries()` + deduplicação (RAG-Fusion) e retornar trechos citados para exibição em `/chat/`.
- [ ] Passar histórico recente da sessão web para `ask_diegoclaw()` permitindo perguntas de acompanhamento.
- [ ] Exibir métricas de tokens e custo acumulado no Dashboard (`/`) e por consulta em `/chat/`.
- [ ] Permitir marcar gaps pendentes como resolvidos em `/knowledge/` atualizando `knowledge/GAPS.md`.
- [ ] Cobrir todas as novas funcionalidades com testes automatizados em `web/core/tests.py`.
