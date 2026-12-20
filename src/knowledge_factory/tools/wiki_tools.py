"""LangChain tools that give an agent read access to the wiki and the single
write path it is allowed to use: proposing a diff, never writing a page
directly. The same functions are reused, unmodified, by the MCP server."""
from __future__ import annotations

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from knowledge_factory.schemas import PageStatus
from knowledge_factory.wiki.store import WikiStore


class ReadPageArgs(BaseModel):
    topic: str = Field(description="The topic/slug of the page to read, e.g. 'rimborso_promo'.")


class SearchArgs(BaseModel):
    query: str = Field(description="Free-text query to search across active wiki pages.")
    k: int = Field(default=5, description="Max number of results to return.")


class ProposeUpdateArgs(BaseModel):
    topic: str = Field(description="Topic/slug this page belongs to. Stable across revisions of the same page.")
    title: str = Field(description="Human-readable title of the page.")
    body: str = Field(description="Full Markdown body of the page (Problema / Causa / Procedura sections).")
    source_event_id: str = Field(description="Id of the event (ticket, incident, ...) that justifies this change.")
    action: str = Field(default="update", description="'create', 'update' or 'obsolete'.")
    valid_until: str = Field(default="", description="ISO date the content stops being valid, or empty if evergreen.")
    status: str = Field(default="active", description="'active', 'obsolete' or 'draft'.")
    rationale: str = Field(default="", description="One or two sentences on why this change is proposed.")


def make_wiki_tools(store: WikiStore) -> list[StructuredTool]:
    def read_index() -> str:
        """Return the wiki index: topic, title, status and validity of every page."""
        return store.read_index()

    def read_page(topic: str) -> str:
        """Return the full Markdown of a page, or PAGE_NOT_FOUND."""
        page = store.read_page(topic)
        return page if page is not None else "PAGE_NOT_FOUND"

    def search_wiki(query: str, k: int = 5) -> str:
        """Search active pages by free text, ranked by relevance. Use this before
        assuming a topic has no page: an exact topic slug may differ from the
        wording of the incoming event."""
        hits = store.search(query, k=k)
        if not hits:
            return "NO_MATCHES"
        return "\n".join(f"- {h.topic} (score={h.score:.2f}): {h.snippet}" for h in hits)

    def propose_update(
        topic: str,
        title: str,
        body: str,
        source_event_id: str,
        action: str = "update",
        valid_until: str = "",
        status: str = "active",
        rationale: str = "",
    ) -> str:
        """Propose creating, updating or marking a page obsolete. Never writes the
        page directly: saves a diff pending human approval and returns its id."""
        proposal = store.propose(
            topic=topic,
            title=title,
            body=body,
            source_event_id=source_event_id,
            action=action,
            valid_until=valid_until or None,
            status=PageStatus(status),
            rationale=rationale,
        )
        return f"proposal {proposal.id} saved for topic '{topic}' (action={action})"

    def list_expired_pages() -> str:
        """List topics of active pages whose valid_until date has passed."""
        expired = store.find_expired()
        return ", ".join(expired) if expired else "NONE"

    return [
        StructuredTool.from_function(func=read_index, name="read_index", args_schema=None),
        StructuredTool.from_function(func=read_page, name="read_page", args_schema=ReadPageArgs),
        StructuredTool.from_function(func=search_wiki, name="search_wiki", args_schema=SearchArgs),
        StructuredTool.from_function(func=propose_update, name="propose_update", args_schema=ProposeUpdateArgs),
        StructuredTool.from_function(func=list_expired_pages, name="list_expired_pages", args_schema=None),
    ]
