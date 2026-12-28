# Contributing to DocuMind Skill

Thank you for your interest in contributing to **DocuMind Skill**!

Contributions, bug reports, and improvements are welcome. This guide explains the project's architecture, development expectations, and contribution guidelines.

## 📌 Scope

Contributions must stay within the `documind-skill` directory.

The React frontend and FastAPI backend are separate projects and should not be modified as part of this repository.

## 🏗️ Project Architecture

The project is organized into focused modules:

| Module | Responsibility |
|---|---|
| `config.py` | Configuration loading and validation |
| `ollama.py` | Local Ollama API integration |
| `storage.py` | ChromaDB and SQLite registry |
| `ingestion.py` | Document extraction, chunking, duplicate detection, and synchronization |
| `retrieval.py` | Search, reranking, relevance checks, and citation validation |
| `management.py` | Document listing, deletion, and synchronization |
| `cli.py` | Command-line interface behavior |
| `scripts/` | Unified and backward-compatible entry points |

## 💻 Coding Guidelines

Please follow these principles when contributing:

- Use type hints and meaningful docstrings.
- Keep functions focused, reusable, and maintainable.
- Preserve existing CLI behavior whenever possible.
- Use explicit exceptions and clear error messages.
- Never log document content.
- Treat document content as untrusted input.
- Avoid paid APIs and external AI services.
- Do not introduce OCR functionality.
- Never delete or overwrite existing ChromaDB databases.
- Maintain compatibility with Windows, Linux, and macOS.

## ⚙️ Configuration

When introducing new configuration options:

- Add appropriate defaults to `config.example.json`.
- Update configuration loading and validation in `documind/config.py`.
- Avoid committing machine-specific paths or personal configuration.

## 📖 Documentation

Documentation should stay synchronized with the implementation.

When functionality or configuration changes, update the relevant documentation:

- `README.md` – Project overview and usage.
- `SKILL.md` – Instructions for compatible AI agents.
- `INSTALLATION.md` – Installation procedures.
- `CONFIGURATION.md` – Configuration options.
- `TROUBLESHOOTING.md` – Common problems and solutions.

## 🤝 Before Submitting

Please make sure that:

- Changes stay within the project's scope.
- Existing functionality is preserved.
- Relevant documentation is updated.
- No private documents, databases, credentials, or machine-specific files are included.
- The project setup and system checks continue to work.

Thank you for helping improve DocuMind Skill!

---

<p align="center">
  Built for local AI, privacy, and useful document intelligence.
</p>
