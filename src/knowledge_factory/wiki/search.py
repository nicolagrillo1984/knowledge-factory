"""Retrieval over the wiki pages. Two interchangeable backends, same
interface (`build(documents)` / `query(text, k)`):

- `TfidfIndex` (default) — no extra dependency beyond scikit-learn, fully
  offline, good enough for most wiki sizes.
- `EmbeddingIndex` — a local sentence-transformers model (no external API
  key, no network call per query beyond the one-time model download), for
  better semantic recall once the wiki grows past what TF-IDF handles well.

Select with `KFACTORY_SEARCH_BACKEND=tfidf|embeddings`; install the
`embeddings` extra (`pip install -e ".[embeddings]"`) to use the second one.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass
class SearchHit:
    topic: str
    score: float
    snippet: str


def _snippet(body: str) -> str:
    return body.strip().splitlines()[0][:200] if body.strip() else ""


class SearchIndex(Protocol):
    def build(self, documents: dict[str, str]) -> None: ...
    def query(self, text: str, k: int = 5) -> list[SearchHit]: ...


class TfidfIndex:
    def __init__(self) -> None:
        self._vectorizer = None
        self._matrix = None
        self._topics: list[str] = []
        self._bodies: list[str] = []

    def build(self, documents: dict[str, str]) -> None:
        from sklearn.feature_extraction.text import TfidfVectorizer

        self._topics = list(documents.keys())
        self._bodies = list(documents.values())
        if not self._bodies:
            self._vectorizer = None
            self._matrix = None
            return
        self._vectorizer = TfidfVectorizer(stop_words=None, max_features=20000)
        self._matrix = self._vectorizer.fit_transform(self._bodies)

    def query(self, text: str, k: int = 5) -> list[SearchHit]:
        if not self._topics or self._vectorizer is None or self._matrix is None:
            return []
        from sklearn.metrics.pairwise import cosine_similarity

        query_vec = self._vectorizer.transform([text])
        scores = cosine_similarity(query_vec, self._matrix)[0]
        ranked = sorted(zip(self._topics, scores, self._bodies), key=lambda x: x[1], reverse=True)
        return [
            SearchHit(topic=topic, score=float(score), snippet=_snippet(body))
            for topic, score, body in ranked[:k]
            if score > 0
        ]


class EmbeddingIndex:
    """Local sentence-transformers embeddings, cosine similarity. Requires
    the `embeddings` extra; raises a clear error otherwise rather than
    failing on an unrelated import error deep in the call stack."""

    MODEL_NAME = "all-MiniLM-L6-v2"

    def __init__(self) -> None:
        self._model = None
        self._embeddings = None
        self._topics: list[str] = []
        self._bodies: list[str] = []

    def _ensure_model(self):
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer
            except ImportError as exc:  # pragma: no cover - exercised only without the extra
                raise ImportError(
                    "KFACTORY_SEARCH_BACKEND=embeddings requires the 'embeddings' extra: "
                    'pip install -e ".[embeddings]"'
                ) from exc
            self._model = SentenceTransformer(self.MODEL_NAME)
        return self._model

    def build(self, documents: dict[str, str]) -> None:
        self._topics = list(documents.keys())
        self._bodies = list(documents.values())
        if not self._bodies:
            self._embeddings = None
            return
        model = self._ensure_model()
        self._embeddings = model.encode(self._bodies, normalize_embeddings=True)

    def query(self, text: str, k: int = 5) -> list[SearchHit]:
        if not self._topics or self._embeddings is None:
            return []
        import numpy as np

        model = self._ensure_model()
        query_vec = model.encode([text], normalize_embeddings=True)[0]
        scores = self._embeddings @ query_vec
        order = np.argsort(-scores)[:k]
        return [
            SearchHit(topic=self._topics[i], score=float(scores[i]), snippet=_snippet(self._bodies[i]))
            for i in order
            if scores[i] > 0
        ]


def build_search_index(backend: str = "tfidf") -> SearchIndex:
    if backend == "embeddings":
        return EmbeddingIndex()
    if backend == "tfidf":
        return TfidfIndex()
    raise ValueError(f"unknown KFACTORY_SEARCH_BACKEND: {backend!r}")


# Backward-compatible alias (pre-1.1 name).
VectorIndex = TfidfIndex
