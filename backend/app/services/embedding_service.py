"""Deterministic local embeddings + text similarity helpers.

The dev/test environment has no pgvector or embedding provider, so vectors are
hashed bag-of-words (64 dims) stored as JSON text. `EmbeddingService.model_name`
identifies the scheme so a real provider can be swapped in later.
"""
import hashlib
import json
import math
import re
from typing import Iterable

_TOKEN_RE = re.compile(r"[a-z0-9]+")
DIMENSIONS = 64


def tokens(text: str) -> list[str]:
    return _TOKEN_RE.findall((text or "").lower())


def normalize_text(text: str) -> str:
    return " ".join(tokens(text))


def normalized_hash(text: str) -> str:
    return hashlib.sha256(normalize_text(text).encode("utf-8")).hexdigest()


def exact_hash(text: str) -> str:
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()


def trigrams(text: str) -> set[str]:
    normalized = normalize_text(text)
    padded = f"  {normalized} "
    return {padded[i : i + 3] for i in range(len(padded) - 2)}


def trigram_similarity(a: str, b: str) -> float:
    ta, tb = trigrams(a), trigrams(b)
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


class EmbeddingService:
    model_name = "mock-hash-64"

    def embed(self, text: str) -> list[float]:
        vector = [0.0] * DIMENSIONS
        for token in tokens(text):
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "big") % DIMENSIONS
            vector[index] += 1.0 if digest[4] % 2 == 0 else -1.0
        norm = math.sqrt(sum(v * v for v in vector))
        if norm:
            vector = [v / norm for v in vector]
        return vector

    def to_json(self, vector: Iterable[float]) -> str:
        return json.dumps([round(v, 6) for v in vector])

    def from_json(self, payload: str | None) -> list[float]:
        if not payload:
            return []
        try:
            value = json.loads(payload)
            return [float(v) for v in value]
        except (ValueError, TypeError):
            return []

    @staticmethod
    def cosine(a: list[float], b: list[float]) -> float:
        if not a or not b or len(a) != len(b):
            return 0.0
        dot = sum(x * y for x, y in zip(a, b))
        na = math.sqrt(sum(x * x for x in a))
        nb = math.sqrt(sum(y * y for y in b))
        if not na or not nb:
            return 0.0
        return max(0.0, min(1.0, dot / (na * nb)))


embedding_service = EmbeddingService()
