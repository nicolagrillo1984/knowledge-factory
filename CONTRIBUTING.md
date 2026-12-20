# Contributing

## Setup

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
pytest -q
```

## Project layout

See [`docs/architecture.md`](docs/architecture.md). In short: `wiki/` is the
knowledge store, `ingestion/` normalizes incoming events, `agents/knowledge/`
and `agents/sdlc/` are the two agent crews, `api/` is the REST backend and
GUI, `mcp_server/` is the MCP server, `cli.py` wires all of it to the
`kfactory` command.

## Guidelines

- Anything that writes a wiki page or a code file goes through a proposal
  (`WikiStore.propose` / `RepoSandbox.propose_patch`), never a direct write.
  This is the project's core safety property — don't bypass it, even for a
  "trusted" automated path; add an explicit auto-approval rule instead.
- Tests that don't need a live model call should not require one — see
  `tests/test_wiki_store.py` and `tests/test_api_smoke.py` for the pattern.
  Agent-level tests that do call a model are welcome but should be marked so
  they can be skipped without an API key configured.
- Keep the wiki/schema layer (`wiki/`, `schemas.py`, `ingestion/`) free of
  any LangChain or MCP import — it should remain usable as a plain library.

## Adding an ingestion source

Add field-name mappings to `ingestion/normalizer.py`, or write a dedicated
normalizer module if the source's shape is too different from the default
one, and return a `ResolutionEvent`. Nothing downstream needs to change.

## Adding an SDLC role or middleware

Add a role to `agents/sdlc/roles.py` (a title + system prompt is all that's
required to try it) and, if it should run by default, add its key to
`DEFAULT_PIPELINE` in `agents/sdlc/orchestrator.py`.
