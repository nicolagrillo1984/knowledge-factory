#!/usr/bin/env bash
# Local install for macOS/Linux: creates a venv, installs the package, and
# prepares a .env file. Run from the repository root: ./scripts/install.sh
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"

if [ ! -d .venv ]; then
  python3 -m venv .venv
fi

./.venv/bin/python -m pip install --upgrade pip
./.venv/bin/python -m pip install -e ".[dev]"

if [ ! -f .env ]; then
  cp .env.example .env
  echo "Created .env from .env.example — set ANTHROPIC_API_KEY before running kfactory."
fi

echo
echo "Installed. Activate the environment with:"
echo "  source .venv/bin/activate"
echo "Then run:"
echo "  kfactory init"
echo "  kfactory serve"
