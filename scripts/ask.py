"""Backward-compatible wrapper for DocuMind answers."""

from pathlib import Path
import sys


SKILL_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL_ROOT))

from documind.cli import ask_main


if __name__ == "__main__":
    raise SystemExit(ask_main())
