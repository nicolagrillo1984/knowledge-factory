"""Launcher used by the dev-preview config: makes sure KFACTORY_WIKI_DIR and
.env resolve relative to the project root regardless of the caller's cwd."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT / "src"))

import uvicorn

from knowledge_factory.api.app import create_app
from knowledge_factory.config import settings

if __name__ == "__main__":
    uvicorn.run(create_app(), host=settings.host, port=settings.port)
