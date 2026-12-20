"""Exposes the knowledge base as an MCP server, so any MCP-aware assistant
(not just this project's own agents) can read the wiki, search it, propose
updates and check coverage metrics as tools."""
from __future__ import annotations

import json

from mcp.server.mcpserver import MCPServer

from knowledge_factory.agents.knowledge import AutoApprovalPolicy, UpdateAgent, compute_metrics
from knowledge_factory.config import settings
from knowledge_factory.ingestion import normalize
from knowledge_factory.wiki.store import WikiStore


def build_server(store: WikiStore | None = None) -> MCPServer:
    store = store or WikiStore.from_settings()
    auto_approval = AutoApprovalPolicy.load(settings.auto_approve_policy)
    server = MCPServer(name="knowledge-factory", version="0.1.0")

    @server.tool(description="Return the wiki index: topic, title, status and validity of every page.")
    def wiki_index() -> str:
        return store.read_index()

    @server.tool(description="Return the full Markdown of a wiki page by topic, or PAGE_NOT_FOUND.")
    def wiki_read(topic: str) -> str:
        page = store.read_page(topic)
        return page if page is not None else "PAGE_NOT_FOUND"

    @server.tool(description="Search active wiki pages by free text, ranked by relevance.")
    def wiki_search(query: str, k: int = 5) -> str:
        hits = store.search(query, k=k)
        if not hits:
            return "NO_MATCHES"
        return "\n".join(f"- {h.topic} (score={h.score:.2f}): {h.snippet}" for h in hits)

    @server.tool(description="List pending proposals waiting for human approval.")
    def wiki_pending_proposals() -> str:
        return json.dumps([p.model_dump(mode="json") for p in store.list_proposals()], ensure_ascii=False)

    @server.tool(description="Approve and apply a pending proposal by id.")
    def wiki_apply_proposal(proposal_id: str, approved_by: str = "mcp-client") -> str:
        meta = store.apply_proposal(proposal_id, approved_by=approved_by)
        return f"applied: {meta.topic} is now {meta.status.value}"

    @server.tool(description="Reject and discard a pending proposal by id.")
    def wiki_reject_proposal(proposal_id: str) -> str:
        store.reject_proposal(proposal_id)
        return "rejected"

    @server.tool(description="Return coverage/freshness metrics for the wiki as JSON.")
    def wiki_metrics() -> str:
        return compute_metrics(store).model_dump_json()

    @server.tool(description="Send a raw resolution event (ticket, incident, ...) to the update agent, which may propose a wiki change.")
    def wiki_ingest_event(event_json: str, source: str = "mcp") -> str:
        raw = json.loads(event_json)
        event = normalize(raw, default_source=source)
        agent = UpdateAgent(store, auto_approval=auto_approval)
        result = agent.ingest_detailed(event)
        if result.auto_applied_topics:
            return f"{result.agent_output}\n\n(auto-applied: {', '.join(result.auto_applied_topics)})"
        return result.agent_output

    return server


def main() -> None:
    build_server().run(transport="stdio")


if __name__ == "__main__":
    main()
