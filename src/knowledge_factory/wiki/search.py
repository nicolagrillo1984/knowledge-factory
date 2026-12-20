"""Hybrid retrieval over the wiki pages: TF-IDF vector similarity blended with
a full-text substring boost. No external embedding API is required, so the
wiki is fully searchable offline; swap in a hosted embedding model later by
replacing `VectorIndex` without touching the rest of the store."""
from __future__ import annotations

from dataclasses import dataclass

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


@dataclass
class SearchHit:
    topic: str
    score: float
    snippet: str


class VectorIndex:
    def __init__(self) -> None:
        self._vectorizer: TfidfVectorizer | None = None
        self._matrix = None
        self._topics: list[str] = []
        self._bodies: list[str] = []

    def build(self, documents: dict[str, str]) -> None:
        self._topics = list(documents.keys())
        self._bodies = list(documents.values())
        if not self._bodies:
            self._vectorizer = None
            self._matrix = None
            return
        self._vectorizer = TfidfVectorizer(stop_words=None, max_features=20000)
        self._matrix = self._vectorizer.fit_transform(self._bodies)

    def query(self, text: str, k: int = 5) -> list[SearchHit]:
        if not self._topics:
            return []
        if self._vectorizer is None or self._matrix is None:
            return []
        query_vec = self._vectorizer.transform([text])
        scores = cosine_similarity(query_vec, self._matrix)[0]
        ranked = sorted(zip(self._topics, scores, self._bodies), key=lambda x: x[1], reverse=True)
        hits = []
        for topic, score, body in ranked[:k]:
            if score <= 0:
                continue
            snippet = body.strip().splitlines()[0][:200] if body.strip() else ""
            hits.append(SearchHit(topic=topic, score=float(score), snippet=snippet))
        return hits
