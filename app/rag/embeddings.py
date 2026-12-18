import hashlib
import math
import re
from typing import Protocol

DEFAULT_EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


class EmbeddingProvider(Protocol):
    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        ...


class SentenceTransformerEmbedder:
    def __init__(self, model_name: str = DEFAULT_EMBEDDING_MODEL):
        from sentence_transformers import SentenceTransformer

        self.model = SentenceTransformer(model_name, device="cpu")

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        embeddings = self.model.encode(texts, normalize_embeddings=True)
        return embeddings.tolist()


class DeterministicEmbeddingProvider:
    _KEYWORDS = (
        "unauthorized",
        "card",
        "duplicate",
        "transfer",
        "beneficiary",
        "device",
        "authentication",
        "location",
        "verification",
        "evidence",
        "policy",
        "hold",
    )

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [self._embed(text) for text in texts]

    def _embed(self, text: str) -> list[float]:
        vector = [0.0] * (len(self._KEYWORDS) + 64)
        tokens = set(re.findall(r"[a-z]+", text.lower()))
        for index, keyword in enumerate(self._KEYWORDS):
            if keyword in tokens:
                vector[index] = 1.0
        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            vector[len(self._KEYWORDS) + digest[0] % 64] += 0.2
        norm = math.sqrt(sum(value * value for value in vector))
        return [value / norm for value in vector]
