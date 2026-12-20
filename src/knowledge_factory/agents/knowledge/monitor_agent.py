"""The monitor agent: watches incoming queries and flags where the wiki is
weak right now — low-relevance retrieval, answers contradicted after the
fact, or pages whose validity window has already closed."""
from __future__ import annotations

import json

from knowledge_factory.agents.base import build_agent, run_agent
from knowledge_factory.schemas import QueryLogEntry
from knowledge_factory.tools import make_wiki_tools
from knowledge_factory.wiki.store import WikiStore

SYSTEM_PROMPT = """You are the monitor agent of a self-updating knowledge base.
You receive a batch of recent query-log entries as JSON (query, retrieved_topics,
top_score, contradicted_by_operator, contradicted_by_customer).

Use list_expired_pages and read_index for extra context, then produce a short
report with three sections:
- Weak retrieval: queries where top_score is low or retrieved_topics is empty.
- Contradicted answers: entries where contradicted_by_operator or
  contradicted_by_customer is true, with the topic that needs attention.
- Expired pages: topics returned by list_expired_pages.

Be concise and specific (cite the query text and topic). You never write to the
wiki — that is the update agent's job; you only report."""


class MonitorAgent:
    def __init__(self, store: WikiStore, **agent_kwargs):
        self.store = store
        self.agent = build_agent(SYSTEM_PROMPT, make_wiki_tools(store), name="monitor_agent", **agent_kwargs)

    def run(self, query_log: list[QueryLogEntry]) -> str:
        payload = json.dumps([q.model_dump(mode="json") for q in query_log], ensure_ascii=False)
        return run_agent(self.agent, payload)
