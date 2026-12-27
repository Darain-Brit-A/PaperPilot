import hashlib
import re

import numpy as np

from . import config

DIM = 384


class HashEmbedder:
    """Offline fake: bag of hashed words. Deterministic, no model download."""

    topic_threshold = 0.6

    def passages(self, texts: list[str]) -> list[np.ndarray]:
        out = []
        for text in texts:
            v = np.zeros(DIM)
            for word in re.findall(r"\w+", text.lower()):
                v[int.from_bytes(hashlib.md5(word.encode()).digest()[:4], "big") % DIM] += 1
            norm = np.linalg.norm(v)
            if not norm:
                v[0] = norm = 1.0
            out.append(v / norm)
        return out

    def query(self, text: str) -> np.ndarray:
        return self.passages([text])[0]


class FastEmbedder:
    topic_threshold = 0.8

    def __init__(self):
        from fastembed import TextEmbedding

        self.model = TextEmbedding("BAAI/bge-small-en-v1.5", cache_dir=config.get("MODEL_CACHE") or None)

    def passages(self, texts):
        return list(self.model.passage_embed(texts))

    def query(self, text):
        return next(iter(self.model.query_embed(text)))


def make_embedder():
    return HashEmbedder() if config.get("EMBEDDER") == "hash" else FastEmbedder()
