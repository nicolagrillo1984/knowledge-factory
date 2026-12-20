"""Git-backed versioning for a wiki instance. Every applied change is a commit,
so `git log` / `git show` on the wiki directory is always the audit trail."""
from __future__ import annotations

from pathlib import Path

from git import InvalidGitRepositoryError, NoSuchPathError, Repo


class WikiVersioning:
    def __init__(self, root: Path):
        self.root = root
        try:
            self.repo = Repo(root)
        except (InvalidGitRepositoryError, NoSuchPathError):
            self.repo = Repo.init(root)
            (root / ".gitkeep").touch(exist_ok=True)
            self.repo.index.add([".gitkeep"])
            self.repo.index.commit("chore: initialize wiki")

    def commit(self, paths: list[Path], message: str, author_name: str = "knowledge-factory") -> str:
        rel = [str(p.relative_to(self.root)) for p in paths]
        self.repo.index.add(rel)
        commit = self.repo.index.commit(message, author_date=None)
        return commit.hexsha

    def history(self, path: Path, max_count: int = 20) -> list[dict]:
        rel = str(path.relative_to(self.root))
        commits = list(self.repo.iter_commits(paths=rel, max_count=max_count))
        return [
            {"sha": c.hexsha[:8], "message": c.message.strip(), "date": c.committed_datetime.isoformat()}
            for c in commits
        ]
