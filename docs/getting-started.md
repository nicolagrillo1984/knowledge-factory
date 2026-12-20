# Getting started

## Install

```powershell
git clone https://github.com/nicolagrillo1984/knowledge-factory.git
cd knowledge-factory
python -m venv .venv
.venv\Scripts\activate
pip install -e .
copy .env.example .env
```

Edit `.env` and set `ANTHROPIC_API_KEY`. The default model is Claude; set
`KFACTORY_LLM_PROVIDER=openai` and `OPENAI_API_KEY` to use OpenAI instead —
every agent is built against the plain LangChain chat-model interface, so no
code changes are needed.

On macOS/Linux, replace the venv activation line with `source .venv/bin/activate`.

## Try it

```powershell
kfactory init
```

This creates an empty wiki at `./workspace_wiki` (override with
`KFACTORY_WIKI_DIR`). Feed it the bundled sample events:

```powershell
Get-Content examples\sample_events.jsonl | ForEach-Object {
  $_ | Out-File -Encoding utf8 .\_event.json
  kfactory ingest .\_event.json
}
```

Then look at what the update agent proposed:

```powershell
kfactory proposals
kfactory approve <proposal-id>
kfactory metrics
```

## Run the dashboard

```powershell
kfactory serve
```

Open http://127.0.0.1:8420 — browse pages, review proposals with an inline
diff, search, and paste a new event in by hand.

## Run the MCP server

```powershell
kfactory mcp
```

Point any MCP-aware client at this command over stdio to give it direct,
tool-level access to the knowledge base (read, search, propose, approve).

## Bulk-import from a CSV export

```powershell
kfactory ingest-csv examples\sample_events.csv
```

(export your ticketing system's resolved cases to CSV with columns the
normalizer recognizes — see `docs/architecture.md` — and point this at it).

## Wire up a real ticketing system

Point its outgoing webhook at `POST /api/webhook/<source-name>` on your
running `kfactory serve` instance; any JSON body the normalizer can read
works. See `docs/architecture.md` for the recognized field names.

## Trust a topic enough to skip human approval

Copy `examples/auto_approve.example.yaml`, list the topics/actions you've
reviewed enough to trust, and set `KFACTORY_AUTO_APPROVE_POLICY` to its path
in `.env`. Everything not listed still requires approval as before.

## Run the SDLC crew on this (or any) repo

```powershell
kfactory sdlc-run "Add a /api/health endpoint that returns {status: ok}" --repo .
```

Patches land under `.sdlc_proposals/` in the target repo; review and apply
them the same way you review a wiki proposal.
