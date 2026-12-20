# Knowledge Factory

A knowledge base that keeps itself fresh.

Most knowledge bases are a photograph: documents get loaded, indexed, wired
up to a model — and from that moment on they age. Knowledge Factory is built
the other way around: the knowledge store is a plain, versioned Markdown
wiki, and a crew of agents sits next to it to monitor what's weak, measure
what's healthy, and turn real resolutions — support tickets, incident
write-ups, chat transcripts, anything with a problem and a documented fix —
into new or revised pages. A second, independent crew can evolve the product
itself end to end, from spec to a reviewed, tested, documented release.

Nothing an agent writes lands directly. Every change — to the wiki or to the
codebase — is a diff sitting in a review queue until a human (or, once a
given kind of change has proven itself, an automated rule) approves it.

![Dashboard overview](docs/images/dashboard-overview.jpg)

## Why

A static knowledge base answers questions about the world as it was on the
day it was built. The things that actually change it day to day — a new
kind of support case, a procedure that shifted, a promotion that just
expired — happen in people's heads and in closed tickets, not in the
documents a RAG pipeline was indexed from. Knowledge Factory closes that
loop: the same resolution that closes a ticket is the input that updates the
knowledge base, so the next person — human or agent — doesn't start from
zero.

## What's inside

- **An LLM wiki** — Markdown pages with YAML frontmatter (status, validity
  window, sources), a generated index, a changelog, and full git history for
  every applied change.
- **A knowledge-loop crew** (LangChain, model-agnostic) — a monitor agent
  that flags weak retrieval and contradicted answers, a measure agent that
  reports coverage and freshness, and an update agent that proposes new
  pages, revisions or obsolescence marks from real resolution events.
- **An SDLC crew** — product manager, architect, engineer, code reviewer, QA
  engineer, security reviewer, technical writer and release engineer agents,
  chained into one pipeline that can take a change request and turn it into
  reviewed, tested, documented patches — including patches to this project
  itself.
- **An MCP server** — the wiki's read/search/propose/approve operations
  exposed as MCP tools, so any MCP-aware assistant can use the knowledge base
  directly.
- **A REST API + dashboard** — browse pages, review proposals with an inline
  diff and one-click approve/reject, search, and ingest an event by hand.
- **Ingestion connectors** — a generic `/api/webhook/{source}` endpoint for
  any ticketing/chat system's outgoing webhook, and a CSV bulk-import.
- **An auto-approval policy** — once a topic's update agent proposals have
  proven reliable, let that specific topic/action combination skip the
  human-approval step, opt-in and disabled by default.
- **A CLI** (`kfactory`) for every one of the above, for scripting and CI.

See [`docs/architecture.md`](docs/architecture.md) for how the pieces fit
together and [`docs/agents.md`](docs/agents.md) for what each agent does.

## Quickstart

```powershell
git clone https://github.com/nicolagrillo1984/knowledge-factory.git
cd knowledge-factory
python -m venv .venv
.venv\Scripts\activate
pip install -e .
copy .env.example .env
# edit .env: set ANTHROPIC_API_KEY (or switch provider — see docs/agents.md)

kfactory init
kfactory serve
```

Open http://127.0.0.1:8420. Full walkthrough, including the bundled sample
events and the SDLC crew, in [`docs/getting-started.md`](docs/getting-started.md).

## Status

Early and actively evolving. The wiki store, the knowledge-loop crew, the
MCP server, the REST API/dashboard, the SDLC crew, pluggable search
(TF-IDF/local embeddings), webhook/CSV ingestion and opt-in auto-approval
are implemented and tested; see [`CONTRIBUTING.md`](CONTRIBUTING.md) for how
to help extend it further — hosted-embedding backends, more ready-made
ticketing-system connectors, and more SDLC middleware are open directions.

## License

MIT — see [`LICENSE`](LICENSE).
