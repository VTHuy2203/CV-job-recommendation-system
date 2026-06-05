# -*- coding: utf-8 -*-
"""Embedding helpers for the optional RAG layer.

The preferred provider is local Ollama with ``nomic-embed-text``. A local
hashing fallback is kept so the web app and tests do not break when Ollama or
the embedding model is not available.
"""

from __future__ import annotations

import json
import logging
import os
import urllib.error
import urllib.request

import numpy as np
from sklearn.feature_extraction.text import HashingVectorizer
from sklearn.preprocessing import normalize


LOGGER = logging.getLogger(__name__)

DEFAULT_EMBED_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
DEFAULT_EMBED_MODEL = os.environ.get("OLLAMA_EMBED_MODEL", "nomic-embed-text")
DEFAULT_EMBED_TIMEOUT = int(os.environ.get("OLLAMA_EMBED_TIMEOUT", "5"))
ALLOW_HASH_FALLBACK = os.environ.get("RAG_ALLOW_LOCAL_HASH_FALLBACK", "1") != "0"


class EmbeddingError(RuntimeError):
    """Raised when no embedding provider can produce vectors."""


class EmbeddingClient:
    def __init__(
        self,
        model_name: str | None = None,
        base_url: str | None = None,
        timeout: int = DEFAULT_EMBED_TIMEOUT,
        allow_hash_fallback: bool = ALLOW_HASH_FALLBACK,
    ):
        self.model_name = model_name or DEFAULT_EMBED_MODEL
        self.base_url = (base_url or DEFAULT_EMBED_BASE_URL).rstrip("/")
        self.timeout = timeout
        self.allow_hash_fallback = allow_hash_fallback
        self._ollama_disabled_reason: str | None = None
        self._hashing = HashingVectorizer(
            n_features=384,
            alternate_sign=False,
            norm=None,
            analyzer="word",
            ngram_range=(1, 2),
            lowercase=True,
        )

    def embed_texts(self, texts: list[str]) -> tuple[list[list[float]], dict]:
        clean_texts = [str(text or "").strip() for text in texts]
        if not clean_texts:
            return [], {"provider": "none", "model": None, "fallback": False}

        if self._ollama_disabled_reason:
            if not self.allow_hash_fallback:
                raise EmbeddingError(self._ollama_disabled_reason)
            vectors = self._embed_with_hashing(clean_texts)
            return vectors, {
                "provider": "local_hashing",
                "model": "HashingVectorizer(384)",
                "fallback": True,
                "fallback_reason": self._ollama_disabled_reason,
            }

        try:
            vectors = self._embed_with_ollama(clean_texts)
            return vectors, {
                "provider": "ollama",
                "model": self.model_name,
                "base_url": self.base_url,
                "fallback": False,
            }
        except Exception as exc:
            self._ollama_disabled_reason = str(exc)
            LOGGER.warning("[rag_embedding] ollama embedding failed: %s", exc)
            if not self.allow_hash_fallback:
                raise EmbeddingError(str(exc)) from exc
            vectors = self._embed_with_hashing(clean_texts)
            return vectors, {
                "provider": "local_hashing",
                "model": "HashingVectorizer(384)",
                "fallback": True,
                "fallback_reason": str(exc),
            }

    def embed_text(self, text: str) -> tuple[list[float], dict]:
        vectors, info = self.embed_texts([text])
        if not vectors:
            raise EmbeddingError("No embedding vector produced.")
        return vectors[0], info

    def _embed_with_ollama(self, texts: list[str]) -> list[list[float]]:
        # Newer Ollama endpoint supports batched input.
        try:
            payload = {"model": self.model_name, "input": texts}
            result = self._post_json("/api/embed", payload)
            embeddings = result.get("embeddings")
            if embeddings and len(embeddings) == len(texts):
                return [_normalize_vector(vec) for vec in embeddings]
        except Exception:
            if len(texts) != 1:
                # Fall through to per-text legacy endpoint.
                pass
            else:
                raise

        vectors = []
        for text in texts:
            payload = {"model": self.model_name, "prompt": text}
            result = self._post_json("/api/embeddings", payload)
            vec = result.get("embedding")
            if not vec:
                raise EmbeddingError("Ollama returned an empty embedding.")
            vectors.append(_normalize_vector(vec))
        return vectors

    def _post_json(self, path: str, payload: dict) -> dict:
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_url}{path}",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            raise EmbeddingError(f"Ollama HTTP {exc.code}: {body}") from exc

    def _embed_with_hashing(self, texts: list[str]) -> list[list[float]]:
        matrix = self._hashing.transform(texts)
        matrix = normalize(matrix)
        return [row.toarray().ravel().astype(float).tolist() for row in matrix]


def _normalize_vector(vector) -> list[float]:
    arr = np.asarray(vector, dtype=float)
    norm = np.linalg.norm(arr)
    if norm > 0:
        arr = arr / norm
    return arr.tolist()
