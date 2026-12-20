"""Model provider abstraction. Anthropic Claude is the default and the
recommended choice for the agent crew, but `model_id()` returns a plain
LangChain provider-prefixed string (e.g. "anthropic:claude-opus-5-5"), so
`create_agent` can resolve any provider LangChain supports — switching models
is a configuration change, not a code change."""
from __future__ import annotations

from knowledge_factory.config import settings


def model_id(provider: str | None = None, model: str | None = None) -> str:
    provider = (provider or settings.llm_provider).lower()
    model = model or settings.llm_model
    return f"{provider}:{model}"
