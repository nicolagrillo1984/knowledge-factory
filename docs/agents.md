# The agent crew

Knowledge Factory ships two independent crews. They share the same
construction helper (`agents/base.py`, built on `langchain.agents.create_agent`)
and the same safety rule — an agent's only write path is a *proposal*, never
a direct write — but they operate on different things.

## Knowledge-loop crew: keeps the wiki itself fresh

| Agent | Reads | Writes | Job |
|---|---|---|---|
| `MonitorAgent` | query log, wiki index | nothing (report only) | flags weak retrieval, contradicted answers, expired pages |
| `MeasureAgent` | wiki pages, proposals | nothing (report only) | coverage/freshness metrics + a written summary |
| `UpdateAgent` | a `ResolutionEvent`, the matching page | a pending proposal | creates, revises or obsoletes a page |

Run them from `knowledge_factory.agents.knowledge`, or trigger the update
agent indirectly through the GUI's "Ingest event" tab, the CLI's `ingest`
command, or the MCP tool `wiki_ingest_event`.

## SDLC crew: evolves the codebase

| Role | Produces |
|---|---|
| Product Manager | a spec: problem, goal, non-goals, acceptance criteria |
| Architect | an implementation plan: files, data flow, trade-offs |
| Engineer | patch proposals implementing the plan |
| Code Reviewer | a list of correctness/security/style findings |
| QA / Test Engineer | test-file patches + a test run |
| Security Reviewer | severity-rated findings on the changed surface |
| Technical Writer | a documentation patch for the shipped change |
| Release / DevOps Engineer | a go/no-go release note based on the test run |

`SDLCOrchestrator.run(change_request)` chains all eight in order, feeding
each stage's output to the next. You can also run a single role directly
with `SDLCOrchestrator.run_role(role_key, input_text)` — useful when you
only want, say, a security review of an existing change.

This crew is how the project is meant to update and redeploy *itself*: point
`--repo` at the knowledge-factory checkout, describe the change, review the
patches it proposes under `.sdlc_proposals/`, apply the ones you approve,
and ship.

## Swapping the model

Every agent resolves its model through `knowledge_factory.llm.model_id()`,
which returns a LangChain provider-prefixed string
(`"anthropic:claude-opus-5-5"` by default). Set `KFACTORY_LLM_PROVIDER` and
`KFACTORY_LLM_MODEL` in `.env` to point at any provider LangChain's
`init_chat_model` supports — no code changes required.
