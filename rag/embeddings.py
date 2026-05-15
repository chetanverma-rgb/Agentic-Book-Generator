from __future__ import annotations

import hashlib
import math
from typing import List

from app.config import settings


class EmbeddingProvider:
    """Deterministic local embedding facade for RAG demos and tests."""

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._hash_embedding(text) for text in texts]

    def _hash_embedding(self, text: str, dims: int = 64) -> list[float]:
        vector = [0.0] * dims
        for word in text.lower().split():
            digest = hashlib.sha256(word.encode("utf-8")).digest()
            idx = digest[0] % dims
            vector[idx] += 1.0
        norm = math.sqrt(sum(value * value for value in vector)) or 1.0
        return [value / norm for value in vector]
