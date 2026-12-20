# Architecture

Knowledge Factory has four layers. Each one is a plain Python package under
`src/knowledge_factory/`, so you can use the wiki store on its own, without
any of the agent machinery, if that's all you need.

## 1. Ingestion (`ingestion/`)

Raw events from any source (ticketing system, chat export, incident tool,
CSV row, a webhook payload) are normalized into one schema,
`ResolutionEvent` (`schemas.py`). Two concrete entry points ship out of the
box: `POST /api/webhook/{source}` (point any ticketing/chat system's
outgoing webhook here) and `kfactory ingest-csv` / `ingestion/connectors/csv_import.py`
for a bulk CSV export.

```json
{
  "source": "ticket",
  "source_id": "T-10423",
  "topic": "refund_promo",
  "problem": "...",
  "resolution_steps": ["..."],
  "outcome": "resolved",
  "operator_id": "..."
}
```

`ingestion/normalizer.py` maps common field-name variants (`id`/`ticket_id`,
`description`/`subject`, `steps`, `agent_id`, ...) onto this schema and keeps
anything else under `extra`. Write your own normalizer for a source with an
unusual shape; everything downstream only ever sees a `ResolutionEvent`.

## 2. The wiki store (`wiki/`)

The knowledge base itself: one Markdown file per topic under `pages/`, each
with a YAML frontmatter block (title, status, creation/verification/validity
dates, source ids), an `index.md` generated from those pages, a `log.md`
changelog, and a `proposals/` queue.

- `frontmatter.py` — parse/render of the page format.
- `store.py` — `WikiStore`: read pages, list/propose/apply/reject changes,
  rebuild the index, find pages past their `valid_until` date.
- `search.py` — pluggable retrieval over active pages: TF-IDF by default (no
  extra dependency), or a local sentence-transformers embedding index
  (`KFACTORY_SEARCH_BACKEND=embeddings`, `pip install -e ".[embeddings]"`)
  for better semantic recall as the wiki grows, with no external API key.
- `versioning.py` — every applied change is a git commit in the wiki
  directory, so `git log` there is the audit trail.

**The one rule that keeps this safe**: nothing but `apply_proposal()` ever
writes a page, and that is normally called from a human action (the GUI's
Approve button, the CLI's `approve` command, or the MCP tool
`wiki_apply_proposal`) — never by an agent directly. The one controlled
exception is `AutoApprovalPolicy` (`agents/knowledge/auto_approval.py`): a
YAML file naming trusted topic/action combinations, consulted after each
update-agent run. Disabled (and therefore strictly safer) by default — see
`examples/auto_approve.example.yaml`. Every auto-applied change is still a
normal git commit, never a silent write.

## 3. The knowledge-loop agents (`agents/knowledge/`)

Three LangChain agents (built with `langchain.agents.create_agent`, model
configurable via `KFACTORY_LLM_PROVIDER`/`KFACTORY_LLM_MODEL`), matching the
three jobs a self-updating knowledge base needs:

- **`UpdateAgent`** — the only one allowed to touch the wiki, and only
  through the `propose_update` tool. Given a `ResolutionEvent`, it decides
  whether to create a page, revise one, mark one obsolete, or do nothing.
- **`MonitorAgent`** — given a batch of query-log entries (what was asked,
  what was retrieved, whether an operator or customer later contradicted the
  answer), reports weak retrieval, contradicted answers and expired pages.
- **`MeasureAgent`** — `compute_metrics()` computes coverage/freshness
  numbers deterministically (pages by status, expired-but-unmarked pages,
  topics seen in events but missing a page, weak-retrieval query count,
  pending proposals); the agent then turns those numbers into a short
  written insight, never inventing figures of its own.

## 4. The SDLC crew (`agents/sdlc/`)

A second, independent set of agents that can evolve *the product itself* —
or any repository you point them at — end to end: product manager, architect,
engineer, code reviewer, QA engineer, security reviewer, technical writer and
release engineer (`roles.py`), chained by `SDLCOrchestrator.run()`.

The same discipline as the wiki applies: an agent's only write path is
`propose_patch`, which saves a pending patch under `.sdlc_proposals/` in the
target repo. A human applies it (or automates that step once a given role
has proven reliable on a given kind of change) — the orchestrator automates
the hand-offs between roles, never the approval.

## Interfaces

- **CLI** (`cli.py`, entry point `kfactory`) — init, serve, mcp, ingest,
  metrics, proposals/approve/reject, sdlc-run.
- **REST API + GUI** (`api/`) — FastAPI backend, a small dependency-free
  dashboard (`api/static/`) for browsing pages, reviewing/approving
  proposals with an inline diff, searching, and ingesting an event by hand.
- **MCP server** (`mcp_server/server.py`) — the same wiki operations exposed
  as MCP tools (`wiki_index`, `wiki_read`, `wiki_search`,
  `wiki_pending_proposals`, `wiki_apply_proposal`, `wiki_reject_proposal`,
  `wiki_metrics`, `wiki_ingest_event`), so any MCP-aware assistant can use
  the knowledge base directly, not just this project's own agents.
