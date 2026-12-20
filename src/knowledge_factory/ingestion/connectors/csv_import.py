"""Bulk-import resolved cases from a CSV export — the common shape a
ticketing system's "export to CSV" button produces. Column names are
flexible: anything `normalize()` already recognizes (problem/description,
resolution_steps/steps as a `;`-separated cell, outcome, operator_id/agent_id,
...) is picked up; unrecognized columns are kept under `extra`."""
from __future__ import annotations

import csv
from pathlib import Path
from typing import Iterator

from knowledge_factory.ingestion.normalizer import normalize
from knowledge_factory.schemas import ResolutionEvent

_LIST_COLUMNS = {"resolution_steps", "steps"}


def events_from_csv(path: str | Path, *, default_source: str = "csv", encoding: str = "utf-8") -> Iterator[ResolutionEvent]:
    with Path(path).open(newline="", encoding=encoding) as fh:
        for row in csv.DictReader(fh):
            raw: dict = {k: v for k, v in row.items() if v not in (None, "")}
            for col in _LIST_COLUMNS:
                if col in raw and isinstance(raw[col], str):
                    raw[col] = [step.strip() for step in raw[col].split(";") if step.strip()]
            yield normalize(raw, default_source=default_source)
