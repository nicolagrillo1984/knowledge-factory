"""REST API + static GUI for Knowledge Factory: browse the wiki, review and
approve/reject pending proposals, trigger ingestion and watch coverage
metrics. This is the same WikiStore the agents and the MCP server use —
the GUI is just another client of it."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from knowledge_factory.agents.knowledge import AutoApprovalPolicy, MeasureAgent, MonitorAgent, UpdateAgent, compute_metrics
from knowledge_factory.config import settings
from knowledge_factory.ingestion import normalize
from knowledge_factory.schemas import PageMeta, Proposal, ResolutionEvent
from knowledge_factory.wiki.store import WikiStore

STATIC_DIR = Path(__file__).parent / "static"


class IngestPayload(BaseModel):
    event: dict[str, Any]
    source: str = "api"


class SearchQuery(BaseModel):
    query: str
    k: int = 5


def create_app(store: WikiStore | None = None) -> FastAPI:
    store = store or WikiStore.from_settings()
    auto_approval = AutoApprovalPolicy.load(settings.auto_approve_policy)
    app = FastAPI(title="Knowledge Factory", version="0.1.0")

    @app.get("/api/pages", response_model=list[PageMeta])
    def list_pages() -> list[PageMeta]:
        return store.list_pages()

    @app.get("/api/pages/{topic}")
    def get_page(topic: str) -> dict[str, Any]:
        text = store.read_page(topic)
        if text is None:
            raise HTTPException(404, "page not found")
        return {"topic": topic, "markdown": text}

    @app.get("/api/proposals", response_model=list[Proposal])
    def list_proposals() -> list[Proposal]:
        return store.list_proposals()

    @app.post("/api/proposals/{proposal_id}/approve")
    def approve_proposal(proposal_id: str, approved_by: str = "gui-user") -> PageMeta:
        try:
            return store.apply_proposal(proposal_id, approved_by=approved_by)
        except Exception as exc:  # noqa: BLE001 - surfaced to the caller as 404/400
            raise HTTPException(404, str(exc)) from exc

    @app.post("/api/proposals/{proposal_id}/reject")
    def reject_proposal(proposal_id: str) -> dict[str, str]:
        store.reject_proposal(proposal_id)
        return {"status": "rejected"}

    @app.get("/api/metrics")
    def metrics() -> dict[str, Any]:
        return compute_metrics(store).model_dump(mode="json")

    @app.post("/api/ingest")
    def ingest(payload: IngestPayload) -> dict[str, Any]:
        event: ResolutionEvent = normalize(payload.event, default_source=payload.source)
        agent = UpdateAgent(store, auto_approval=auto_approval)
        result = agent.ingest_detailed(event)
        return {
            "status": "processed",
            "agent_output": result.agent_output,
            "new_proposal_ids": result.new_proposal_ids,
            "auto_applied_topics": result.auto_applied_topics,
        }

    @app.post("/api/webhook/{source}")
    def webhook(source: str, payload: dict[str, Any]) -> dict[str, Any]:
        """Generic ingestion endpoint for an external ticketing/chat system:
        point its outgoing webhook here with any JSON shape `normalize()`
        can read, tagged with a `source` name of your choosing."""
        event = normalize(payload, default_source=source)
        agent = UpdateAgent(store, auto_approval=auto_approval)
        result = agent.ingest_detailed(event)
        return {
            "status": "processed",
            "agent_output": result.agent_output,
            "new_proposal_ids": result.new_proposal_ids,
            "auto_applied_topics": result.auto_applied_topics,
        }

    @app.post("/api/search")
    def search(payload: SearchQuery) -> list[dict[str, Any]]:
        hits = store.search(payload.query, k=payload.k)
        return [{"topic": h.topic, "score": h.score, "snippet": h.snippet} for h in hits]

    if STATIC_DIR.exists():
        app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")

    return app
