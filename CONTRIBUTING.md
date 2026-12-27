# Contributing

## Scope

Contributions should stay within `documind-skill`. Do not modify the separate
React frontend or FastAPI backend.

## Architecture

- `documind/config.py`: configuration loading and validation
- `documind/ollama.py`: local Ollama API integration
- `documind/storage.py`: ChromaDB and SQLite registry
- `documind/ingestion.py`: extraction, chunking, duplicate detection, and
  synchronization
- `documind/retrieval.py`: semantic, keyword, hybrid retrieval, reranking,
  relevance checks, and citation validation
- `documind/management.py`: document listing, deletion, and synchronization
- `documind/cli.py`: command-line behavior
- `scripts/`: backward-compatible and unified entry points

## Coding expectations

- Use type hints and docstrings.
- Keep functions reusable and focused.
- Preserve existing CLI behavior where possible.
- Use explicit exceptions and clear error messages.
- Do not log document content.
- Treat document content as untrusted data.
- Do not add paid APIs or external AI services.
- Do not add OCR.
- Do not delete or overwrite existing ChromaDB databases.
- Keep setup portable across Windows, Linux, and macOS.

## Configuration

Add defaults to `config.example.json` and `documind/config.py`.
Keep machine-specific paths out of committed configuration.

## Documentation

Update relevant documentation when behavior or configuration changes:

- `README.md`
- `SKILL.md`
- `INSTALLATION.md`
- `CONFIGURATION.md`
- `TROUBLESHOOTING.md`
