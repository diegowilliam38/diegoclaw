"""RAG-Fusion Expert Mode + LLM inference service (OpenAI primary + DeepSeek fallback)."""
import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any

import chromadb
from django.conf import settings
from openai import OpenAI

from .skills_service import get_skill_prompt

os.environ.setdefault('CHROMA_TELEMETRY', 'false')

COLLECTION_NAME = 'diegoclaw_knowledge'

BASE_SYSTEM_PROMPT = (
    'Você é o DiegoClaw, assistente técnico pessoal e consultor especialista de Diego William. '
    'Responda em português do Brasil com precisão, clareza e profundidade técnica. '
    'Quando houver evidências recuperadas do RAG, sintetize-as de forma consultiva com citações das obras '
    '(nunca faça copy-paste literal). Se a cobertura for parcial ou blind_spot, seja transparente sobre a lacuna.'
)

# USD per 1M tokens (reference rates)
MODEL_PRICING = {
    'gpt-4o-mini': (0.15, 0.60),
    'deepseek-chat': (0.14, 0.28),
}


def compute_coverage(count: int) -> str:
    """Compute RAG coverage level matching `src/utils/rag.ts`."""
    if count <= 0:
        return 'blind_spot'
    if count < 5:
        return 'partial'
    return 'full'


def estimate_cost(model_used: str, prompt_tokens: int, completion_tokens: int) -> float:
    """Estimate USD cost for a completion call."""
    in_rate, out_rate = MODEL_PRICING.get(model_used, (0.15, 0.60))
    cost = (prompt_tokens / 1_000_000) * in_rate + (completion_tokens / 1_000_000) * out_rate
    return round(cost, 6)


def get_chroma_collection() -> tuple[Any | None, str]:
    """Connect to ChromaDB via HTTP (:8002) with transparent PersistentClient fallback."""
    abs_db_path = settings.DIEGOCLAW_ROOT / 'chroma_db'
    try:
        db_path = os.path.relpath(abs_db_path, os.getcwd())
    except ValueError:
        db_path = str(abs_db_path)

    host = os.environ.get('CHROMA_HOST', 'localhost')
    port = int(os.environ.get('CHROMA_PORT', '8002'))

    try:
        client = chromadb.HttpClient(host=host, port=port)
        client.heartbeat()
        return client.get_or_create_collection(name=COLLECTION_NAME), 'http'
    except Exception:
        try:
            client = chromadb.PersistentClient(path=db_path)
            return client.get_or_create_collection(name=COLLECTION_NAME), 'local'
        except Exception:
            return None, 'offline'


def get_knowledge_stats() -> dict[str, Any]:
    collection, mode = get_chroma_collection()
    if collection is None:
        return {'total_chunks': 0, 'mode': 'offline'}
    try:
        return {'total_chunks': collection.count(), 'mode': mode}
    except Exception:
        return {'total_chunks': 0, 'mode': 'offline'}


def _cache_path() -> Path:
    return settings.DIEGOCLAW_ROOT / 'chroma_db' / 'embedding_cache.json'


def _load_embedding_cache() -> dict[str, list[float]]:
    path = _cache_path()
    if path.exists():
        try:
            return json.loads(path.read_text(encoding='utf-8'))
        except Exception:
            return {}
    return {}


def _save_embedding_cache(cache: dict[str, list[float]]) -> None:
    path = _cache_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(cache, ensure_ascii=False), encoding='utf-8')
    except Exception:
        pass


def _embed_query(query: str, client: OpenAI) -> list[float]:
    cache = _load_embedding_cache()
    key = hashlib.md5(query.lower().strip().encode('utf-8')).hexdigest()
    if key in cache:
        return cache[key]

    response = client.embeddings.create(model='text-embedding-3-small', input=query)
    embedding = response.data[0].embedding
    cache[key] = embedding
    _save_embedding_cache(cache)
    return embedding


def search_knowledge(query: str, n_results: int = 8) -> dict[str, Any]:
    """Query ChromaDB and return documents, metadata sources and coverage."""
    api_key = os.environ.get('OPENAI_API_KEY')
    collection, mode = get_chroma_collection()
    if not api_key or collection is None:
        return {'results': [], 'coverage': 'blind_spot', 'mode': mode}

    try:
        openai_client = OpenAI(api_key=api_key)
        embedding = _embed_query(query, openai_client)
        raw = collection.query(query_embeddings=[embedding], n_results=n_results)
        docs = (raw.get('documents') or [[]])[0]
        metas = (raw.get('metadatas') or [[]])[0]

        results = []
        for idx, text in enumerate(docs):
            meta = metas[idx] if idx < len(metas) and metas[idx] else {}
            results.append({'text': text, 'metadata': meta})

        return {
            'results': results,
            'coverage': compute_coverage(len(results)),
            'mode': mode,
        }
    except Exception:
        return {'results': [], 'coverage': 'blind_spot', 'mode': mode}


def expand_queries(question: str) -> list[str]:
    """Generate up to 3 semantic variations for RAG-Fusion (silent fallback to [question])."""
    api_key = os.environ.get('OPENAI_API_KEY')
    if not api_key or len(question.strip()) < 8:
        return [question]
    try:
        client = OpenAI(api_key=api_key)
        resp = client.chat.completions.create(
            model='gpt-4o-mini',
            messages=[
                {
                    'role': 'system',
                    'content': 'Gere 2 variações curtas de busca semântica em português para a pergunta abaixo, uma por linha, sem numeração.',
                },
                {'role': 'user', 'content': question},
            ],
            temperature=0.2,
            max_tokens=90,
        )
        raw = (resp.choices[0].message.content or '').splitlines()
        variants = [question] + [line.strip('-• ').strip() for line in raw if line.strip()][:2]
        return list(dict.fromkeys(variants))[:3]
    except Exception:
        return [question]


def search_knowledge_fusion(query: str, n_results: int = 8) -> dict[str, Any]:
    """Multi-query RAG-Fusion with deduplication."""
    queries = expand_queries(query)
    seen: set[str] = set()
    merged: list[dict[str, Any]] = []
    mode = 'offline'

    for q in queries:
        res = search_knowledge(q, n_results=n_results)
        mode = res.get('mode', mode)
        for item in res.get('results', []):
            sig = hashlib.md5(item['text'].strip()[:200].encode('utf-8', errors='ignore')).hexdigest()
            if sig not in seen:
                seen.add(sig)
                merged.append(item)
            if len(merged) >= n_results:
                break
        if len(merged) >= n_results:
            break

    return {
        'results': merged[:n_results],
        'coverage': compute_coverage(len(merged)),
        'mode': mode,
        'queries_used': queries,
    }


def _extract_usage(resp: Any) -> tuple[int, int]:
    usage = getattr(resp, 'usage', None)
    if not usage:
        return 0, 0
    pt = getattr(usage, 'prompt_tokens', 0)
    ct = getattr(usage, 'completion_tokens', 0)
    return (pt if isinstance(pt, int) else 0), (ct if isinstance(ct, int) else 0)


def _call_llm(messages: list[dict[str, str]]) -> tuple[str, str, int, int]:
    """Call OpenAI gpt-4o-mini with automatic fallback to DeepSeek."""
    openai_key = os.environ.get('OPENAI_API_KEY')
    if openai_key:
        try:
            client = OpenAI(api_key=openai_key)
            resp = client.chat.completions.create(
                model='gpt-4o-mini',
                messages=messages,
                temperature=0.3,
            )
            pt, ct = _extract_usage(resp)
            return resp.choices[0].message.content or '', 'gpt-4o-mini', pt, ct
        except Exception as openai_err:
            deepseek_key = os.environ.get('DEEPSEEK_API_KEY')
            if not deepseek_key:
                raise openai_err

    deepseek_key = os.environ.get('DEEPSEEK_API_KEY')
    if deepseek_key:
        ds_client = OpenAI(api_key=deepseek_key, base_url='https://api.deepseek.com')
        resp = ds_client.chat.completions.create(
            model='deepseek-chat',
            messages=messages,
            temperature=0.3,
        )
        pt, ct = _extract_usage(resp)
        return resp.choices[0].message.content or '', 'deepseek-chat', pt, ct

    raise RuntimeError('Nenhuma chave de API configurada (OPENAI_API_KEY ou DEEPSEEK_API_KEY).')


def ask_diegoclaw(
    question: str,
    skill_name: str = 'diegoclaw-assistant',
    history: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    """Full RAG-Fusion Expert Mode pipeline with multi-turn session history."""
    started = time.perf_counter()
    rag = search_knowledge_fusion(question, n_results=8)
    results = rag['results']
    coverage = rag['coverage']

    persona = get_skill_prompt(skill_name)
    system_parts = [BASE_SYSTEM_PROMPT]
    if persona:
        system_parts.append(f'## Persona Ativa ({skill_name})\n{persona[:3000]}')

    sources: list[str] = []
    evidences: list[dict[str, str]] = []
    if results:
        evidence_lines = []
        for idx, item in enumerate(results, start=1):
            meta = item.get('metadata') or {}
            source_name = str(meta.get('source') or meta.get('book') or meta.get('filename') or 'Base DiegoClaw')
            if source_name not in sources:
                sources.append(source_name)
            snippet = item['text'][:600]
            evidences.append({'source': source_name, 'text': snippet[:320]})
            evidence_lines.append(f'[{idx}] ({source_name}): {snippet}')
        rag_block = '\n\n'.join(evidence_lines)
        system_parts.append(
            f'## Evidências Recuperadas (Cobertura: {coverage})\n{rag_block}'
        )
    else:
        system_parts.append(
            '## Evidências Recuperadas (Cobertura: blind_spot)\n'
            'Nenhum trecho relevante foi encontrado na base vetorial. Responda com transparência sobre a lacuna.'
        )

    messages: list[dict[str, str]] = [{'role': 'system', 'content': '\n\n'.join(system_parts)}]
    if history:
        for turn in history[-4:]:
            if turn.get('question'):
                messages.append({'role': 'user', 'content': turn['question']})
            if turn.get('answer'):
                messages.append({'role': 'assistant', 'content': turn['answer'][:1200]})
    messages.append({'role': 'user', 'content': question})

    answer, model_used, prompt_tokens, completion_tokens = _call_llm(messages)
    latency_ms = int((time.perf_counter() - started) * 1000)
    cost_usd = estimate_cost(model_used, prompt_tokens, completion_tokens)

    return {
        'answer': answer,
        'coverage': coverage,
        'model_used': model_used,
        'sources': sources,
        'evidences': evidences[:5],
        'prompt_tokens': prompt_tokens,
        'completion_tokens': completion_tokens,
        'estimated_cost_usd': cost_usd,
        'latency_ms': latency_ms,
    }
