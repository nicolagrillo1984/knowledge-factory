"""The measure agent: computes coverage/freshness metrics deterministically
(no LLM needed for the numbers themselves — they must be trustworthy) and,
separately, asks the model to turn those numbers into a short written
insight report for a human audience."""
from __future__ import annotations

import json

from knowledge_factory.agents.base import build_agent, run_agent
from knowledge_factory.schemas import CoverageMetrics, PageStatus, QueryLogEntry, ResolutionEvent
from knowledge_factory.wiki.store import WikiStore

SYSTEM_PROMPT = """You are the measure agent of a self-updating knowledge base.
You receive precomputed coverage metrics as JSON. Write a short (5-8 lines)
report in plain language: what is healthy, what is weak, and one concrete
recommendation for where the update agent's effort should go next. Do not
invent numbers that are not in the JSON you were given."""


def compute_metrics(
    store: WikiStore,
    recent_events: list[ResolutionEvent] | None = None,
    query_log: list[QueryLogEntry] | None = None,
    weak_score_threshold: float = 0.15,
) -> CoverageMetrics:
    pages = store.list_pages()
    active = [p for p in pages if p.status == PageStatus.ACTIVE]
    obsolete = [p for p in pages if p.status == PageStatus.OBSOLETE]
    expired = store.find_expired()

    known_topics = {p.topic for p in pages}
    event_topics = {e.topic for e in (recent_events or []) if e.topic}
    topics_without_pages = sorted(event_topics - known_topics)

    weak = 0
    for entry in query_log or []:
        if not entry.retrieved_topics or entry.top_score < weak_score_threshold:
            weak += 1

    return CoverageMetrics(
        total_pages=len(pages),
        active_pages=len(active),
        obsolete_pages=len(obsolete),
        expired_pages=len(expired),
        topics_without_pages=topics_without_pages,
        weak_retrieval_queries=weak,
        pending_proposals=len(store.list_proposals()),
    )


class MeasureAgent:
    def __init__(self, store: WikiStore, **agent_kwargs):
        self.store = store
        self.agent = build_agent(SYSTEM_PROMPT, tools=[], name="measure_agent", **agent_kwargs)

    def summarize(self, metrics: CoverageMetrics) -> str:
        return run_agent(self.agent, metrics.model_dump_json())
