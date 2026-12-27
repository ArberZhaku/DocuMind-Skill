#!/usr/bin/env sh
set -eu

SKILL_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$SKILL_DIR"

PYTHON_BIN=${PYTHON_BIN:-python3}
if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
    echo "ERROR: Python 3.10 or newer was not found." >&2
    exit 1
fi

"$PYTHON_BIN" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)" ||
{
    echo "ERROR: DocuMind requires Python 3.10 or newer." >&2
    exit 1
}

if [ ! -x ".venv/bin/python" ]; then
    "$PYTHON_BIN" -m venv .venv
fi

.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt

if ! command -v ollama >/dev/null 2>&1; then
    echo "ERROR: Ollama was not found. Install it from https://ollama.com/download" >&2
    exit 1
fi

ollama pull nomic-embed-text
ollama pull qwen2.5:3b

.venv/bin/python scripts/check.py
