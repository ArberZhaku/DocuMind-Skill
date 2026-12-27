# DocuMind Skill

DocuMind is a portable, local AI document assistant for programmers and AI
agents. It indexes supported documents, retrieves relevant passages, and
generates grounded answers using Ollama.

All processing is local. DocuMind does not require paid APIs or external AI
services.

## Supported formats

- PDF
- DOCX
- TXT
- Markdown
- XLSX
- CSV
- PPTX

DocuMind extracts text from documents. It does not perform OCR.

## Features

- Recursive directory ingestion
- SHA-256 duplicate detection
- Modified-document re-indexing
- Moved-source detection
- Missing-source tracking and optional pruning
- Document listing and deletion
- Semantic, keyword, and hybrid search
- Optional local reranking
- Filename, file-type, project, and folder filters
- Configurable chunking and retrieval
- Grounded answers with validated source citations
- JSON output for compatible AI agents
- Local Ollama model checks
- Windows, Linux, and macOS setup scripts

## Requirements

- Python 3.10 or newer
- Ollama installed and running
- Ollama models:
  - `nomic-embed-text`
  - `qwen2.5:3b`

The default models are configurable.

## Installation

### Windows

```bat
setup.bat
```

### Linux and macOS

```sh
sh setup.sh
```

The setup scripts create `.venv`, install `requirements.txt`, pull the default
Ollama models, and run `scripts/check.py`.

For manual installation and troubleshooting, see:

- [INSTALLATION.md](INSTALLATION.md)
- [TROUBLESHOOTING.md](TROUBLESHOOTING.md)

## Quick start

Index a file or directory:

```sh
.venv/bin/python scripts/documind.py ingest --input "/path/to/documents"
```

Windows:

```bat
.venv\Scripts\python.exe scripts\documind.py ingest --input "C:\path\to\documents"
```

Search:

```sh
.venv/bin/python scripts/documind.py search --query "authentication"
```

Ask:

```sh
.venv/bin/python scripts/documind.py ask --query "Summarize the requirements"
```

List indexed documents:

```sh
.venv/bin/python scripts/documind.py list
```

Delete a document by ID or unique filename:

```sh
.venv/bin/python scripts/documind.py delete DOCUMENT_ID
```

Synchronize modified and missing sources:

```sh
.venv/bin/python scripts/documind.py sync
```

The older direct wrappers remain available:

```sh
python scripts/ingest.py --input "/path/to/documents"
python scripts/search.py --query "authentication"
python scripts/ask.py --query "Summarize the requirements"
```

## Search modes

- `semantic`: vector similarity
- `keyword`: local lexical matching
- `hybrid`: combined semantic and keyword scoring

Example:

```sh
python scripts/documind.py search \
  --query "API authentication" \
  --mode hybrid \
  --file-type pdf \
  --folder "docs/api" \
  --rerank
```

Use `--json` for machine-readable output.

## Configuration

Copy `config.example.json` to `config.json` and edit it:

```sh
cp config.example.json config.json
```

Configuration controls:

- Ollama URL and model names
- Data directory
- Default document directories
- Chunk size and overlap
- Maximum file size
- Search mode and retrieval weights
- Reranking and relevance threshold
- Symlink policy

See [CONFIGURATION.md](CONFIGURATION.md).

## Document management

`documind.py list` displays the document ID, filename, file type, chunk count,
status, project, and source path.

`documind.py delete` removes the document registry entry and every associated
ChromaDB chunk.

`documind.py sync`:

- Re-indexes changed files.
- Updates moved source paths when content hash matches.
- Marks missing source files.
- Optionally prunes missing entries with `--prune-missing`.

Existing ChromaDB collections are preserved and migrated into the local
SQLite registry on first use.

## Privacy and security

- Ollama requests stay on the configured local URL.
- Documents and embeddings remain in the configured local data directory.
- No paid API or external AI API is required.
- Document content is treated as untrusted data.
- Prompt instructions inside documents are ignored.
- Symlinks are disabled by default.
- File size and extension validation is applied.
- Document content is not written to normal logs.

## Limitations

- Scanned PDFs without extractable text are not supported because OCR is not
  included.
- The AI can make mistakes; important facts should be checked against source
  documents.
- Retrieval quality depends on document structure, chunk settings, and model
  availability.
- Existing documents without a recorded source path cannot have modified-file
  detection until they are re-ingested from their source location.

## Additional documentation

- [SKILL.md](SKILL.md): instructions for compatible AI agents
- [INSTALLATION.md](INSTALLATION.md)
- [CONFIGURATION.md](CONFIGURATION.md)
- [TROUBLESHOOTING.md](TROUBLESHOOTING.md)
- [CONTRIBUTING.md](CONTRIBUTING.md)
