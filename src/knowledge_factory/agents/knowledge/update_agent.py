"""The update agent: the one piece of the loop that is allowed to touch the
wiki, and only through `propose_update` — it never writes a page directly.
It turns a structured resolution event into a new page, a revision of an
existing one, or an obsolescence mark."""
from __future__ import annotations

from knowledge_factory.agents.base import build_agent, run_agent
from knowledge_factory.schemas import ResolutionEvent
from knowledge_factory.tools import make_wiki_tools
from knowledge_factory.wiki.store import WikiStore

SYSTEM_PROMPT = """You are the update agent of a self-updating knowledge base.
You receive a resolution event (problem, resolution_steps, outcome) as JSON.

1. Read the index and find the matching topic, if any (use search_wiki if the
   topic isn't obvious from the index alone — the event may word it differently).
2. If a page exists for that topic, read it and compare it with the event.
3. If the problem is new, propose a new page with sections: Problema, Causa, Procedura.
4. If the procedure changed, propose a revised page.
5. If the resolution contradicts the existing page, propose status='obsolete'
   with a rationale explaining the contradiction.
6. If outcome is not 'resolved', propose nothing and say why.

Only use information present in the event or in the existing page. Never invent
facts. Always call propose_update rather than describing the change in prose —
your prose response should just summarize what you proposed (or why you didn't)."""


class UpdateAgent:
    def __init__(self, store: WikiStore, **agent_kwargs):
        self.store = store
        self.agent = build_agent(SYSTEM_PROMPT, make_wiki_tools(store), name="update_agent", **agent_kwargs)

    def ingest(self, event: ResolutionEvent) -> str:
        return run_agent(self.agent, event.model_dump_json())
