"""Command-line entry point: `kfactory`."""
from __future__ import annotations

import json
from pathlib import Path

import typer
import uvicorn
from rich.console import Console
from rich.table import Table

from knowledge_factory.agents.knowledge import AutoApprovalPolicy, MeasureAgent, MonitorAgent, UpdateAgent, compute_metrics
from knowledge_factory.agents.sdlc import SDLCOrchestrator
from knowledge_factory.config import settings
from knowledge_factory.ingestion import normalize
from knowledge_factory.ingestion.connectors import events_from_csv
from knowledge_factory.wiki.store import WikiStore

app = typer.Typer(no_args_is_help=True, add_completion=False, help="Knowledge Factory: a self-updating knowledge base.")
console = Console()


def _store() -> WikiStore:
    return WikiStore.from_settings()


def _auto_approval() -> AutoApprovalPolicy:
    return AutoApprovalPolicy.load(settings.auto_approve_policy)


@app.command()
def init(wiki_dir: Path = typer.Option(None, help="Where to create the wiki. Defaults to KFACTORY_WIKI_DIR.")):
    """Create an empty wiki instance (index, pages/, proposals/, a git repo)."""
    WikiStore(wiki_dir or settings.wiki_dir)
    console.print(f"[green]Wiki initialized[/] at {wiki_dir or settings.wiki_dir}")


@app.command()
def serve(host: str = typer.Option(None), port: int = typer.Option(None)):
    """Serve the REST API + GUI dashboard."""
    from knowledge_factory.api.app import create_app

    uvicorn.run(create_app(_store()), host=host or settings.host, port=port or settings.port)


@app.command()
def mcp():
    """Run the MCP server over stdio, for use from an MCP-aware client."""
    from knowledge_factory.mcp_server.server import build_server

    build_server(_store()).run(transport="stdio")


@app.command()
def ingest(event_file: Path):
    """Normalize a JSON event file and send it through the update agent."""
    raw = json.loads(event_file.read_text(encoding="utf-8"))
    event = normalize(raw)
    result = UpdateAgent(_store(), auto_approval=_auto_approval()).ingest_detailed(event)
    console.print(result.agent_output)
    if result.auto_applied_topics:
        console.print(f"[green]Auto-applied[/]: {', '.join(result.auto_applied_topics)}")


@app.command("ingest-csv")
def ingest_csv(csv_file: Path, source: str = "csv"):
    """Bulk-import resolved cases from a CSV export, one update-agent call per row."""
    store = _store()
    policy = _auto_approval()
    for event in events_from_csv(csv_file, default_source=source):
        result = UpdateAgent(store, auto_approval=policy).ingest_detailed(event)
        console.print(f"[bold]{event.source_id}[/] {result.agent_output}")
        if result.auto_applied_topics:
            console.print(f"  [green]auto-applied[/]: {', '.join(result.auto_applied_topics)}")


@app.command()
def metrics():
    """Print current coverage/freshness metrics."""
    m = compute_metrics(_store())
    table = Table(show_header=False)
    for field, value in m.model_dump(mode="json").items():
        table.add_row(field, str(value))
    console.print(table)


@app.command()
def proposals():
    """List pending wiki proposals."""
    store = _store()
    for p in store.list_proposals():
        console.print(f"[bold]{p.id}[/] {p.topic} ({p.action}) from {p.source_event_id}")


@app.command()
def approve(proposal_id: str, approved_by: str = "cli-user"):
    """Approve and apply a pending proposal."""
    meta = _store().apply_proposal(proposal_id, approved_by=approved_by)
    console.print(f"[green]Applied[/] {meta.topic} -> {meta.status.value}")


@app.command()
def reject(proposal_id: str):
    """Reject and discard a pending proposal."""
    _store().reject_proposal(proposal_id)
    console.print("[yellow]Rejected[/]")


@app.command("sdlc-run")
def sdlc_run(change_request: str, repo: Path = typer.Option(Path("."), help="Repo root the SDLC crew operates on.")):
    """Run the full SDLC agent crew (PM -> architect -> engineer -> review -> QA -> security -> docs -> release) for a change request."""
    report = SDLCOrchestrator(repo_root=repo).run(change_request)
    console.print(report.as_markdown())


@app.command("sdlc-patches")
def sdlc_patches(repo: Path = typer.Option(Path("."), help="Repo root to list pending patches for.")):
    """List pending code patches proposed by the SDLC crew."""
    from knowledge_factory.agents.sdlc.repo_tools import RepoSandbox

    for patch in RepoSandbox(repo).list_patch_proposals():
        console.print(f"[bold]{patch.id}[/] {patch.path} ({patch.role}) - {patch.rationale}")


@app.command("sdlc-apply")
def sdlc_apply(patch_id: str, repo: Path = typer.Option(Path("."), help="Repo root the patch applies to.")):
    """Apply a pending code patch proposed by the SDLC crew."""
    from knowledge_factory.agents.sdlc.repo_tools import RepoSandbox

    target = RepoSandbox(repo).apply_patch(patch_id)
    console.print(f"[green]Applied[/] {target}")


if __name__ == "__main__":
    app()
