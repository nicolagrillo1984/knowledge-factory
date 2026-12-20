"""Filesystem access for the SDLC crew, sandboxed to one repo root and
applying the same discipline as the wiki: an agent can read freely and run
the test suite, but it can never write a file directly. A code change is a
*patch proposal* sitting in `.sdlc_proposals/` until a human (or the CLI's
`--auto-approve` for a role you have already come to trust) applies it."""
from __future__ import annotations

import json
import subprocess
import uuid
from datetime import datetime
from pathlib import Path

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from knowledge_factory.schemas import utc_now


class PatchProposal(BaseModel):
    id: str
    path: str
    new_content: str
    rationale: str
    role: str
    created_at: datetime = Field(default_factory=utc_now)


class RepoSandbox:
    def __init__(self, root: Path):
        self.root = Path(root).resolve()
        self.proposals_dir = self.root / ".sdlc_proposals"
        self.proposals_dir.mkdir(exist_ok=True)

    def _safe_path(self, relative: str) -> Path:
        candidate = (self.root / relative).resolve()
        if not str(candidate).startswith(str(self.root)):
            raise ValueError(f"path escapes the repo sandbox: {relative!r}")
        return candidate

    def list_dir(self, relative: str = ".") -> list[str]:
        base = self._safe_path(relative)
        return sorted(p.relative_to(self.root).as_posix() for p in base.rglob("*") if p.is_file())

    def read_file(self, relative: str) -> str:
        path = self._safe_path(relative)
        if not path.exists():
            return "FILE_NOT_FOUND"
        return path.read_text(encoding="utf-8", errors="replace")

    def propose_patch(self, relative: str, new_content: str, rationale: str, role: str = "engineer") -> PatchProposal:
        proposal = PatchProposal(
            id=uuid.uuid4().hex[:12], path=relative, new_content=new_content, rationale=rationale, role=role
        )
        (self.proposals_dir / f"{proposal.id}.json").write_text(proposal.model_dump_json(indent=2), encoding="utf-8")
        return proposal

    def list_patch_proposals(self) -> list[PatchProposal]:
        return [
            PatchProposal.model_validate(json.loads(p.read_text(encoding="utf-8")))
            for p in sorted(self.proposals_dir.glob("*.json"))
        ]

    def apply_patch(self, proposal_id: str) -> Path:
        path = self.proposals_dir / f"{proposal_id}.json"
        proposal = PatchProposal.model_validate(json.loads(path.read_text(encoding="utf-8")))
        target = self._safe_path(proposal.path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(proposal.new_content, encoding="utf-8")
        path.unlink()
        return target

    def run_tests(self, test_path: str = "tests") -> str:
        result = subprocess.run(
            ["python", "-m", "pytest", test_path, "-q"],
            cwd=self.root,
            capture_output=True,
            text=True,
            timeout=300,
        )
        return f"exit_code={result.returncode}\n{result.stdout[-4000:]}\n{result.stderr[-2000:]}"

    def git_diff(self) -> str:
        result = subprocess.run(["git", "diff", "--stat"], cwd=self.root, capture_output=True, text=True)
        return result.stdout or "NO_CHANGES"


def make_repo_tools(sandbox: RepoSandbox, role: str) -> list[StructuredTool]:
    def list_dir(relative: str = ".") -> str:
        """List every file under a directory of the repo (relative path)."""
        return "\n".join(sandbox.list_dir(relative))

    def read_file(relative: str) -> str:
        """Read a file's full contents (relative path from the repo root)."""
        return sandbox.read_file(relative)

    def propose_patch(relative: str, new_content: str, rationale: str) -> str:
        """Propose replacing (or creating) a file with new_content. Never writes
        directly: saves a pending patch for human approval and returns its id."""
        proposal = sandbox.propose_patch(relative, new_content, rationale, role=role)
        return f"patch {proposal.id} proposed for {relative}"

    def run_tests() -> str:
        """Run the repo's test suite and return exit code + captured output."""
        return sandbox.run_tests()

    def git_diff_stat() -> str:
        """Show a short stat of the repo's current uncommitted git diff."""
        return sandbox.git_diff()

    return [
        StructuredTool.from_function(func=list_dir, name="list_dir"),
        StructuredTool.from_function(func=read_file, name="read_file"),
        StructuredTool.from_function(func=propose_patch, name="propose_patch"),
        StructuredTool.from_function(func=run_tests, name="run_tests"),
        StructuredTool.from_function(func=git_diff_stat, name="git_diff_stat"),
    ]
