# -*- coding: utf-8 -*-
"""Retriever functions used by Mock Interview and JD explanation."""

from __future__ import annotations

import logging

from config import DOMAIN_KEYWORDS
from services.rag_store import JsonRagStore, lexical_fallback_search


LOGGER = logging.getLogger(__name__)
_STORE = JsonRagStore()
_JOB_INFO = {}
_ROLE_TERMS = set()


def configure_rag(job_info: dict | None = None, index_path: str | None = None) -> None:
    global _STORE, _JOB_INFO, _ROLE_TERMS
    if index_path:
        _STORE = JsonRagStore(index_path=index_path)
    if job_info is not None:
        _JOB_INFO = job_info
        roles = set()
        for info in job_info.values():
            role = str(info.get("role_can") or "").strip()
            if role and role.lower() not in {"other", "unknown"}:
                roles.add(role)
        _ROLE_TERMS = {_norm(role) for role in roles if _norm(role)}


def retrieve_jobs_for_question(cv_text: str, user_question: str, top_k: int = 5) -> dict:
    query = _compose_query(cv_text, user_question)
    return _retrieve(query, top_k=top_k, fallback_query=user_question or cv_text)


def retrieve_related_jobs_for_selected_jd(job_id: str, cv_text: str, top_k: int = 5) -> dict:
    selected = _find_job_text(job_id)
    query = _compose_query(cv_text, selected or str(job_id))
    return _retrieve(query, top_k=top_k, fallback_query=selected or str(job_id))


def retrieve_jobs_by_target_role(cv_text: str, target_role: str, top_k: int = 5) -> dict:
    query = _compose_query(cv_text, f"Target role / ngành nghề mong muốn: {target_role}")
    return _retrieve(query, top_k=top_k, fallback_query=target_role)


def _retrieve(query: str, top_k: int, fallback_query: str) -> dict:
    pool_k = max(int(top_k) * 8, int(top_k), 20)
    try:
        jobs, info = _STORE.query(query, top_k=pool_k)
        if jobs:
            supplemental = lexical_fallback_search(_JOB_INFO, fallback_query or query, top_k=pool_k)
            merged = _merge_jobs(jobs, supplemental)
            reranked = _rerank_by_intent(merged, fallback_query or query)[:top_k]
            LOGGER.info("[rag_retriever] vector results=%s merged=%s top_k=%s", len(jobs), len(merged), top_k)
            return {"retrieved_jobs": reranked, "error": None, "source": "vector", "debug": info}
        LOGGER.warning("[rag_retriever] vector returned no results: %s", info)
    except Exception as exc:
        LOGGER.warning("[rag_retriever] vector retrieval failed: %s", exc)

    fallback_jobs = [_enrich_job_result(dict(item)) for item in lexical_fallback_search(_JOB_INFO, fallback_query or query, top_k=pool_k)]
    fallback = _rerank_by_intent(
        fallback_jobs,
        fallback_query or query,
    )[:top_k]
    return {
        "retrieved_jobs": fallback,
        "error": None if fallback else "rag_index_not_available",
        "source": "lexical_fallback" if fallback else "empty",
        "debug": {"fallback_count": len(fallback)},
    }


def _compose_query(cv_text: str, target_text: str) -> str:
    return (
        "Question or target JD/role:\n"
        f"{target_text or ''}\n\n"
        "Prioritize retrieved JD requirements that answer the question or match the target role above the CV background.\n\n"
        "Candidate CV summary/context:\n"
        f"{(cv_text or '')[:1800]}\n\n"
        "Question or target JD/role repeated for retrieval focus:\n"
        f"{target_text or ''}"
    )


def _norm(value: str) -> str:
    from utils.text_processing import norm_text

    return norm_text(value or "")


def _merge_jobs(primary: list[dict], secondary: list[dict]) -> list[dict]:
    merged = []
    seen = set()
    for item in list(primary or []) + list(secondary or []):
        item = _enrich_job_result(dict(item))
        key = item.get("node_id") or item.get("job_id") or item.get("title")
        if key in seen:
            continue
        seen.add(key)
        merged.append(item)
    return merged


def _enrich_job_result(item: dict) -> dict:
    if item.get("url"):
        return item
    item_job_id = str(item.get("job_id") or "")
    item_node_id = str(item.get("node_id") or "")
    for node_id, info in (_JOB_INFO or {}).items():
        if item_job_id in {str(node_id), str(info.get("job_id")), str(info.get("source_job_id"))} or item_node_id == str(node_id):
            item["url"] = info.get("url") or info.get("job_url") or "#"
            return item
    item["url"] = "#"
    return item


def _extract_query_terms(query_text: str) -> dict:
    q = _norm(query_text)
    tokens = {tok for tok in q.split() if len(tok) >= 3}
    role_hits = []
    for role in _ROLE_TERMS:
        role_tokens = set(role.split())
        if (
            role in q
            or any(_loose_token_match(tok, role_tok) for tok in tokens for role_tok in role_tokens)
        ):
            role_hits.append(role)

    domain_hits = []
    for domain, keywords in DOMAIN_KEYWORDS.items():
        if any(_term_in_text(keyword, q) for keyword in keywords):
            domain_hits.append(domain)

    return {
        "text": q,
        "tokens": tokens,
        "roles": role_hits,
        "domains": domain_hits,
    }


def _rerank_by_intent(jobs: list[dict], query_text: str) -> list[dict]:
    intent = _extract_query_terms(query_text)
    q_tokens = intent["tokens"]
    target_roles = intent["roles"]
    target_domains = intent["domains"]
    has_explicit_target = bool(target_roles or target_domains)

    reranked = []
    for item in jobs or []:
        title = _norm(item.get("title", ""))
        role = _norm(item.get("role", ""))
        domain = _norm(item.get("domain", ""))
        skills = _norm(item.get("skills", ""))
        context = _norm(item.get("context", ""))[:2500]
        haystack = f"{title} {role} {skills} {context}"
        focus_haystack = f"{title} {role} {skills}"
        base = float(item.get("similarity_score") or 0.0)

        boost = 0.0
        aligned = False
        alignment_strength = 0
        if target_roles:
            for target in target_roles:
                target_tokens = {tok for tok in target.split() if len(tok) >= 3}
                if target == role or target in title or target in skills:
                    boost += 1.25
                    aligned = True
                    alignment_strength = max(alignment_strength, 2)
                elif target_tokens and any(
                    _loose_token_match(tok, hay_tok)
                    for tok in target_tokens
                    for hay_tok in set(haystack.split())
                ):
                    boost += 0.55
                    aligned = True
                    alignment_strength = max(alignment_strength, 1)

        if target_domains:
            for target_domain in target_domains:
                keywords = DOMAIN_KEYWORDS.get(target_domain, [])
                if target_domain == domain or any(_term_in_text(keyword, focus_haystack) for keyword in keywords):
                    boost += 0.9
                    aligned = True
                    alignment_strength = max(alignment_strength, 1)

        overlap = len(q_tokens & set(haystack.split()))
        boost += min(overlap * 0.02, 0.2)

        if has_explicit_target and not aligned:
            base *= 0.2
            boost -= 0.5

        ranked = dict(item)
        ranked["intent_aligned"] = aligned
        ranked["intent_alignment_strength"] = alignment_strength
        ranked["similarity_score"] = round(base + boost, 4)
        reranked.append(ranked)

    reranked.sort(
        key=lambda item: (
            1 if item.get("intent_aligned") else 0,
            item.get("intent_alignment_strength", 0),
            item.get("similarity_score", 0.0),
        ),
        reverse=True,
    )
    return reranked


def _term_in_text(term: str, text: str) -> bool:
    term_norm = _norm(term)
    if not term_norm:
        return False
    if " " in term_norm:
        return term_norm in text
    words = set(text.split())
    if term_norm in words:
        return True
    if len(term_norm) >= 4:
        return any(_loose_token_match(term_norm, word) for word in words)
    return False


def _loose_token_match(left: str, right: str) -> bool:
    left = _norm(left)
    right = _norm(right)
    if not left or not right:
        return False
    return left == right or left.rstrip("s") == right.rstrip("s")


def _find_job_text(job_id: str) -> str:
    job_id_str = str(job_id or "")
    for node_id, info in (_JOB_INFO or {}).items():
        if job_id_str in {str(node_id), str(info.get("job_id")), str(info.get("source_job_id"))}:
            return "\n".join([
                f"Title: {info.get('title', '')}",
                f"Role: {info.get('role_can', '')}",
                f"Skills: {', '.join((info.get('prob_skills') or {}).keys())}",
                f"Description: {info.get('description', '')}",
                f"Requirements: {info.get('requirements', '')}",
            ])
    return ""
