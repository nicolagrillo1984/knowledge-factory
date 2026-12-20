"""Read/write of the YAML-frontmatter + Markdown-body page format."""
from __future__ import annotations

import yaml

from knowledge_factory.schemas import PageMeta

_DELIM = "---"


def parse(text: str) -> tuple[PageMeta, str]:
    if not text.startswith(_DELIM):
        raise ValueError("page is missing a YAML frontmatter block")
    _, raw_meta, body = text.split(_DELIM, 2)
    meta = PageMeta.model_validate(yaml.safe_load(raw_meta) or {})
    return meta, body.strip()


def render(meta: PageMeta, body: str) -> str:
    meta_dict = meta.model_dump(mode="json", exclude_none=True)
    front = yaml.safe_dump(meta_dict, allow_unicode=True, sort_keys=False)
    return f"{_DELIM}\n{front}{_DELIM}\n{body.strip()}\n"
