"""Auto-approval policy: lets a specific topic/action combination skip the
human-approval step once it has proven reliable, without weakening the rule
for everything else. Disabled by default — a proposal is only auto-applied
when an explicit policy file says so."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

from knowledge_factory.schemas import Proposal


@dataclass
class AutoApprovalPolicy:
    trusted_topics: set[str] = field(default_factory=set)
    trusted_actions: set[str] = field(default_factory=set)

    @classmethod
    def disabled(cls) -> "AutoApprovalPolicy":
        return cls()

    @classmethod
    def load(cls, path: Path | None) -> "AutoApprovalPolicy":
        if path is None or not path.exists():
            return cls.disabled()
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        return cls(
            trusted_topics=set(data.get("trusted_topics", [])),
            trusted_actions=set(data.get("trusted_actions", ["update"])),
        )

    def should_auto_approve(self, proposal: Proposal) -> bool:
        if not self.trusted_topics or not self.trusted_actions:
            return False
        return proposal.topic in self.trusted_topics and proposal.action in self.trusted_actions
