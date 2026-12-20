"""Runtime configuration, read from the environment (and a local .env file)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def _bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    llm_provider: str
    llm_model: str
    wiki_dir: Path
    host: str
    port: int
    require_approval: bool
    search_backend: str
    auto_approve_policy: Path | None

    @classmethod
    def load(cls) -> "Settings":
        policy_env = os.getenv("KFACTORY_AUTO_APPROVE_POLICY", "").strip()
        return cls(
            llm_provider=os.getenv("KFACTORY_LLM_PROVIDER", "anthropic"),
            llm_model=os.getenv("KFACTORY_LLM_MODEL", "claude-opus-5-5"),
            wiki_dir=Path(os.getenv("KFACTORY_WIKI_DIR", "./workspace_wiki")).resolve(),
            host=os.getenv("KFACTORY_HOST", "127.0.0.1"),
            port=int(os.getenv("KFACTORY_PORT", "8420")),
            require_approval=_bool(os.getenv("KFACTORY_REQUIRE_APPROVAL"), True),
            search_backend=os.getenv("KFACTORY_SEARCH_BACKEND", "tfidf"),
            auto_approve_policy=Path(policy_env).resolve() if policy_env else None,
        )


settings = Settings.load()
