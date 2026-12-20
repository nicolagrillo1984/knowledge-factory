"""The LLM wiki: a directory of Markdown pages with YAML frontmatter, an index,
a pending-proposals queue and a changelog. Agents never write pages directly —
they call `propose()`, a human (or a trusted auto-approval rule) calls
`apply_proposal()`. That separation is what makes the self-updating loop safe.
"""
from __future__ import annotations

import json
import uuid
from datetime import date
from pathlib import Path

from knowledge_factory.schemas import PageMeta, PageStatus, Proposal, utc_now
from knowledge_factory.wiki import frontmatter
from knowledge_factory.wiki.search import build_search_index
from knowledge_factory.wiki.versioning import WikiVersioning


class PageNotFound(Exception):
    pass


class WikiStore:
    def __init__(self, root: Path, use_git: bool = True, search_backend: str = "tfidf"):
        self.root = Path(root)
        self.pages_dir = self.root / "pages"
        self.proposals_dir = self.root / "proposals"
        self.index_path = self.root / "index.md"
        self.log_path = self.root / "log.md"
        for d in (self.root, self.pages_dir, self.proposals_dir):
            d.mkdir(parents=True, exist_ok=True)
        if not self.index_path.exists():
            self.index_path.write_text("| topic | titolo | stato | valido fino a |\n|---|---|---|---|\n")
        if not self.log_path.exists():
            self.log_path.write_text("# Changelog\n\n")
        self.versioning = WikiVersioning(self.root) if use_git else None
        self._search_index = build_search_index(search_backend)
        self._reindex_search()

    @classmethod
    def from_settings(cls) -> "WikiStore":
        from knowledge_factory.config import settings

        return cls(settings.wiki_dir, search_backend=settings.search_backend)

    # -- pages --------------------------------------------------------
    def _page_path(self, topic: str) -> Path:
        return self.pages_dir / f"{topic}.md"

    def list_pages(self) -> list[PageMeta]:
        metas = []
        for path in sorted(self.pages_dir.glob("*.md")):
            meta, _ = frontmatter.parse(path.read_text(encoding="utf-8"))
            metas.append(meta)
        return metas

    def read_page(self, topic: str) -> str | None:
        path = self._page_path(topic)
        return path.read_text(encoding="utf-8") if path.exists() else None

    def get_page_meta(self, topic: str) -> PageMeta | None:
        path = self._page_path(topic)
        if not path.exists():
            return None
        meta, _ = frontmatter.parse(path.read_text(encoding="utf-8"))
        return meta

    def read_index(self) -> str:
        return self.index_path.read_text(encoding="utf-8")

    def rebuild_index(self) -> None:
        rows = ["| topic | titolo | stato | valido fino a |", "|---|---|---|---|"]
        for meta in self.list_pages():
            rows.append(f"| {meta.topic} | {meta.title} | {meta.status.value} | {meta.valid_until or '-'} |")
        self.index_path.write_text("\n".join(rows) + "\n", encoding="utf-8")
        self._reindex_search()

    def find_expired(self) -> list[str]:
        today = date.today()
        return [
            m.topic
            for m in self.list_pages()
            if m.status == PageStatus.ACTIVE and m.valid_until is not None and m.valid_until < today
        ]

    # -- search ---------------------------------------------------------
    def _reindex_search(self) -> None:
        docs = {}
        for path in sorted(self.pages_dir.glob("*.md")):
            meta, body = frontmatter.parse(path.read_text(encoding="utf-8"))
            if meta.status == PageStatus.ACTIVE:
                docs[meta.topic] = f"{meta.title}\n{body}"
        self._search_index.build(docs)

    def search(self, query: str, k: int = 5):
        return self._search_index.query(query, k=k)

    # -- proposals --------------------------------------------------------
    def propose(
        self,
        topic: str,
        title: str,
        body: str,
        source_event_id: str,
        action: str = "update",
        valid_until: str | None = None,
        status: PageStatus = PageStatus.ACTIVE,
        rationale: str = "",
    ) -> Proposal:
        existing = self.get_page_meta(topic)
        meta = PageMeta(
            title=title,
            topic=topic,
            status=status,
            created=existing.created if existing else date.today(),
            last_verified=date.today(),
            valid_until=date.fromisoformat(valid_until) if valid_until else None,
            sources=sorted(set((existing.sources if existing else []) + [source_event_id])),
        )
        old_text = self.read_page(topic) or ""
        new_text = frontmatter.render(meta, body)
        diff = _unified_diff(old_text, new_text, topic)

        proposal = Proposal(
            id=uuid.uuid4().hex[:12],
            topic=topic,
            action=action,
            diff=diff,
            rendered_page=new_text,
            source_event_id=source_event_id,
            rationale=rationale,
        )
        out_path = self.proposals_dir / f"{proposal.id}.json"
        out_path.write_text(proposal.model_dump_json(indent=2), encoding="utf-8")
        return proposal

    def list_proposals(self) -> list[Proposal]:
        out = []
        for path in sorted(self.proposals_dir.glob("*.json")):
            out.append(Proposal.model_validate(json.loads(path.read_text(encoding="utf-8"))))
        return out

    def get_proposal(self, proposal_id: str) -> Proposal | None:
        path = self.proposals_dir / f"{proposal_id}.json"
        if not path.exists():
            return None
        return Proposal.model_validate(json.loads(path.read_text(encoding="utf-8")))

    def reject_proposal(self, proposal_id: str) -> None:
        path = self.proposals_dir / f"{proposal_id}.json"
        if path.exists():
            path.unlink()

    def apply_proposal(self, proposal_id: str, approved_by: str) -> PageMeta:
        proposal = self.get_proposal(proposal_id)
        if proposal is None:
            raise PageNotFound(f"no pending proposal {proposal_id}")
        page_path = self._page_path(proposal.topic)
        page_path.write_text(proposal.rendered_page, encoding="utf-8")
        self.rebuild_index()
        with self.log_path.open("a", encoding="utf-8") as log:
            log.write(
                f"- {utc_now().isoformat()} `{proposal.topic}` "
                f"({proposal.action}) da evento `{proposal.source_event_id}`, approvato da `{approved_by}`\n"
            )
        if self.versioning:
            self.versioning.commit(
                [page_path, self.index_path, self.log_path],
                message=f"{proposal.action}({proposal.topic}): applied proposal {proposal.id}",
            )
        (self.proposals_dir / f"{proposal_id}.json").unlink()
        return self.get_page_meta(proposal.topic)


def _unified_diff(old: str, new: str, topic: str) -> str:
    import difflib

    return "".join(
        difflib.unified_diff(
            old.splitlines(keepends=True),
            new.splitlines(keepends=True),
            fromfile=f"a/{topic}.md",
            tofile=f"b/{topic}.md",
        )
    )
