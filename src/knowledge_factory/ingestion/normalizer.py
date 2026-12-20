"""Turns a raw dict coming from any source (ticketing system, chat export,
incident tool, CSV row, ...) into the common `ResolutionEvent` schema the
rest of the pipeline relies on. Adapt `normalize()` to your own source
systems' field names; everything downstream only ever sees `ResolutionEvent`.
"""
from __future__ import annotations

from typing import Any

from knowledge_factory.schemas import Outcome, ResolutionEvent

_OUTCOME_ALIASES = {
    "resolved": Outcome.RESOLVED,
    "risolto": Outcome.RESOLVED,
    "closed": Outcome.RESOLVED,
    "unresolved": Outcome.UNRESOLVED,
    "open": Outcome.UNRESOLVED,
    "escalated": Outcome.ESCALATED,
    "escalation": Outcome.ESCALATED,
}

_KNOWN_FIELDS = {
    "source", "source_id", "id", "ticket_id", "timestamp", "created_at", "topic",
    "problem", "description", "subject", "resolution_steps", "steps", "outcome",
    "operator_id", "agent_id",
}


def normalize(raw: dict[str, Any], *, default_source: str = "unknown") -> ResolutionEvent:
    outcome_raw = str(raw.get("outcome", "unresolved")).lower()
    extra = {k: v for k, v in raw.items() if k not in _KNOWN_FIELDS}

    kwargs: dict[str, Any] = dict(
        source=raw.get("source", default_source),
        source_id=str(raw.get("source_id") or raw.get("id") or raw.get("ticket_id") or ""),
        topic=raw.get("topic"),
        problem=raw.get("problem") or raw.get("description") or raw.get("subject") or "",
        resolution_steps=raw.get("resolution_steps") or raw.get("steps") or [],
        outcome=_OUTCOME_ALIASES.get(outcome_raw, Outcome.UNRESOLVED),
        operator_id=raw.get("operator_id") or raw.get("agent_id"),
        extra=extra,
    )
    timestamp = raw.get("timestamp") or raw.get("created_at")
    if timestamp:
        kwargs["timestamp"] = timestamp
    return ResolutionEvent(**kwargs)
