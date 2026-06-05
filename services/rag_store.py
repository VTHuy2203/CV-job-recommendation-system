# -*- coding: utf-8 -*-
"""Small local vector store for JD RAG.

The store is intentionally simple and dependency-light. It persists JSON under
``data/rag/job_index.json`` and supports cosine retrieval. This keeps the RAG
layer independent from the existing matching score.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Iterable

import numpy as np

from scoring.skill_variants import detect_domain
from utils.text_processing import norm_text

from services.embedding_client import EmbeddingClient


LOGGER = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INDEX_PATH = ROOT / "data" / "rag" / "job_index.json"


def job_document_from_info(node_id: str, info: dict) -> dict:
    skills = info.get("prob_skills") or {}
    if isinstance(skills, dict):
        skill_names = [name for name, _ in sorted(skills.items(), key=lambda item: item[1], reverse=True)[:20]]
    else:
        skill_names = [str(item) for item in skills[:20]]

    role = info.get("role_can") or info.get("role_canonical") or ""
    text = "\n".join(
        [
            f"Title: {info.get('title', '')}",
            f"Role: {role}",
            f"Company: {info.get('company', '')}",
            f"Location: {info.get('city') or info.get('location', '')}",
            f"Experience: {info.get('exp_bucket') or info.get('experience_bucket', '')}",
            f"Salary: {info.get('sal_bucket') or info.get('salary', '')}",
            f"Skills: {', '.join(skill_names)}",
            f"Description: {info.get('description', '')}",
            f"Requirements: {info.get('requirements', '')}",
        ]
    ).strip()
    domain = detect_domain(text)
    return {
        "id": str(info.get("job_id") or node_id),
        "node_id": str(node_id or info.get("node_id") or ""),
        "text": text,
        "metadata": {
            "job_id": str(info.get("job_id") or ""),
            "node_id": str(node_id or info.get("node_id") or ""),
            "title": str(info.get("title") or ""),
            "role": str(role or ""),
            "domain": str(domain or "general"),
            "company": str(info.get("company") or ""),
            "location": str(info.get("city") or info.get("location") or ""),
            "skills": ", ".join(skill_names[:15]),
            "url": str(info.get("url") or info.get("job_url") or ""),
            "source": str(info.get("source_file") or info.get("source") or ""),
        },
    }


def job_document_from_clean_job(job: dict) -> dict:
    skills_payload = job.get("required_skills") or []
    skill_names = []
    for item in skills_payload[:20]:
        if isinstance(item, dict):
            skill_names.append(str(item.get("name") or ""))
        else:
            skill_names.append(str(item))
    text = "\n".join(
        [
            f"Title: {job.get('title', '')}",
            f"Role: {job.get('role_canonical', '')}",
            f"Company: {job.get('company', '')}",
            f"Location: {job.get('location', '')}",
            f"Experience: {job.get('experience_bucket', '')}",
            f"Salary: {job.get('salary_min', '')} - {job.get('salary_max', '')} {job.get('currency', '')}",
            f"Skills: {', '.join(skill_names)}",
            f"Description: {job.get('description', '')}",
            f"Requirements: {job.get('requirements', '')}",
        ]
    ).strip()
    domain = detect_domain(text)
    return {
        "id": str(job.get("job_id") or ""),
        "node_id": str(job.get("node_id") or ""),
        "text": text,
        "metadata": {
            "job_id": str(job.get("job_id") or ""),
            "node_id": str(job.get("node_id") or ""),
            "title": str(job.get("title") or ""),
            "role": str(job.get("role_canonical") or ""),
            "domain": str(domain or "general"),
            "company": str(job.get("company") or ""),
            "location": str(job.get("location") or ""),
            "skills": ", ".join(skill_names[:15]),
            "source": str(job.get("source_file") or "jobs_clean.json"),
        },
    }


class JsonRagStore:
    def __init__(self, index_path: str | Path | None = None, embedding_client: EmbeddingClient | None = None):
        self.index_path = Path(index_path or os.environ.get("RAG_INDEX_PATH") or DEFAULT_INDEX_PATH)
        self.embedding_client = embedding_client or EmbeddingClient()
        self.documents: list[dict] = []
        self.embeddings: np.ndarray | None = None
        self.info: dict = {}

    def exists(self) -> bool:
        return self.index_path.exists()

    def load(self) -> bool:
        if not self.index_path.exists():
            return False
        payload = json.loads(self.index_path.read_text(encoding="utf-8"))
        self.documents = payload.get("documents") or []
        self.info = payload.get("info") or {}
        vectors = payload.get("embeddings") or []
        self.embeddings = np.asarray(vectors, dtype=float) if vectors else None
        return bool(self.documents) and self.embeddings is not None

    def build(self, documents: Iterable[dict], batch_size: int = 32) -> dict:
        docs = [doc for doc in documents if (doc.get("text") or "").strip()]
        self.index_path.parent.mkdir(parents=True, exist_ok=True)

        vectors = []
        provider_info = {}
        for start in range(0, len(docs), batch_size):
            batch = docs[start:start + batch_size]
            batch_vectors, provider_info = self.embedding_client.embed_texts([doc["text"][:6000] for doc in batch])
            vectors.extend(batch_vectors)
            LOGGER.info("[rag_store] embedded %s/%s JD documents", min(start + batch_size, len(docs)), len(docs))

        payload = {
            "info": {
                "count": len(docs),
                "provider": provider_info,
                "format": "json_cosine_v1",
            },
            "documents": docs,
            "embeddings": vectors,
        }
        self.index_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        self.documents = docs
        self.embeddings = np.asarray(vectors, dtype=float) if vectors else None
        self.info = payload["info"]
        LOGGER.info("[rag_store] wrote index path=%s count=%s", self.index_path, len(docs))
        return self.info

    def query(self, query_text: str, top_k: int = 5) -> tuple[list[dict], dict]:
        if self.embeddings is None or not self.documents:
            if not self.load():
                return [], {"error": "rag_index_not_found", "index_path": str(self.index_path)}

        query_vec, provider = self.embedding_client.embed_text(query_text[:6000])
        q = np.asarray(query_vec, dtype=float)
        if q.ndim != 1 or self.embeddings is None:
            return [], {"error": "invalid_query_embedding"}
        if self.embeddings.ndim != 2 or self.embeddings.shape[1] != q.shape[0]:
            return [], {
                "error": "embedding_dimension_mismatch",
                "index_dim": int(self.embeddings.shape[1]) if self.embeddings.ndim == 2 else None,
                "query_dim": int(q.shape[0]),
                "provider": provider,
                "index": self.info,
                "index_path": str(self.index_path),
            }
        sims = self.embeddings @ q
        order = np.argsort(-sims)[:max(1, int(top_k))]
        results = []
        for idx in order:
            doc = self.documents[int(idx)]
            meta = doc.get("metadata") or {}
            results.append({
                "job_id": meta.get("job_id") or doc.get("id"),
                "node_id": meta.get("node_id") or doc.get("node_id"),
                "title": meta.get("title", ""),
                "role": meta.get("role", ""),
                "domain": meta.get("domain", "general"),
                "company": meta.get("company", ""),
                "location": meta.get("location", ""),
                "skills": meta.get("skills", ""),
                "url": meta.get("url", ""),
                "source": meta.get("source", ""),
                "context": doc.get("text", "")[:1800],
                "similarity_score": round(float(sims[int(idx)]), 4),
            })
        return results, {"provider": provider, "index": self.info, "index_path": str(self.index_path)}


def lexical_fallback_search(job_info: dict, query_text: str, top_k: int = 5) -> list[dict]:
    """Cheap fallback when no vector index is available."""
    q_tokens = {t for t in norm_text(query_text).split() if len(t) >= 3}
    if not q_tokens:
        return []
    scored = []
    for node_id, info in (job_info or {}).items():
        text = info.get("text") or f"{info.get('title', '')} {info.get('description', '')} {info.get('requirements', '')}"
        tokens = {t for t in norm_text(text).split() if len(t) >= 3}
        if not tokens:
            continue
        overlap = len(q_tokens & tokens)
        if overlap <= 0:
            continue
        score = overlap / max(len(q_tokens), 1)
        doc = job_document_from_info(node_id, info)
        meta = doc["metadata"]
        scored.append({
            "job_id": meta.get("job_id"),
            "node_id": meta.get("node_id"),
            "title": meta.get("title"),
            "role": meta.get("role"),
            "domain": meta.get("domain"),
            "company": meta.get("company"),
            "location": meta.get("location"),
            "skills": meta.get("skills"),
            "url": meta.get("url"),
            "source": meta.get("source"),
            "context": doc.get("text", "")[:1800],
            "similarity_score": round(float(score), 4),
        })
    scored.sort(key=lambda item: item["similarity_score"], reverse=True)
    return scored[:top_k]
