# DocuMind Skill

### Your documents. Your AI. Your machine.

**DocuMind** is a local AI document assistant that allows programmers and compatible AI agents to search, retrieve, and understand information from personal document collections.

Powered by **Ollama, ChromaDB, and Retrieval-Augmented Generation (RAG)**, it turns your documents into a searchable knowledge base without relying on paid APIs or cloud-based AI services.

Everything runs locally. Your documents stay on your machine.

---

## ✨ Features

| Feature | Description |
|---|---|
| 📄 Multi-format support | PDF, DOCX, TXT, Markdown, XLSX, CSV, PPTX |
| 🔍 Intelligent search | Semantic, keyword, and hybrid retrieval |
| 🤖 AI-powered answers | Generate answers grounded in document content |
| 📚 Source citations | Answers include validated document references |
| 🔄 Smart synchronization | Detect modified, moved, and missing documents |
| 🧠 Local embeddings | Generate embeddings using Ollama |
| 🎯 Reranking | Optional local reranking for improved retrieval |
| 🔐 Privacy-first | Documents and embeddings remain local |
| ⚙️ Agent integration | JSON output for compatible AI agents |
| 💻 Cross-platform | Windows, Linux, and macOS setup scripts |

## 🏗️ How It Works

DocuMind uses a local Retrieval-Augmented Generation (RAG) pipeline.

1. **Ingest** – Import documents from files or directories.
2. **Extract** – Extract text and split it into manageable chunks.
3. **Embed** – Generate vector embeddings using Ollama.
4. **Store** – Save embeddings and document metadata locally.
5. **Retrieve** – Find relevant passages using semantic, keyword, or hybrid search.
6. **Generate** – Use a local language model to generate grounded answers with source citations.

## 🛠️ Technology Stack

- **Python** – Core application and processing logic
- **Ollama** – Local language models and embeddings
- **ChromaDB** – Vector storage and similarity search
- **SQLite** – Local document registry
- **RAG** – Context-aware document retrieval and generation

## 📂 Supported Formats

- PDF
- DOCX
- TXT
- Markdown
- XLSX
- CSV
- PPTX

> Note: DocuMind extracts existing document text. OCR for scanned documents is not currently supported.

## 🚀 Getting Started

### Requirements

- Python 3.10+
- [Ollama](https://ollama.com/)
- `nomic-embed-text`
- `qwen2.5:3b`

The default models can be changed through configuration.

### Installation

**Windows**

```powershell
setup.bat
```

**Linux / macOS**

```bash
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

**2. Search your knowledge base**

```bash
python scripts/documind.py search --query "authentication"
```

**3. Ask questions about your documents**

```bash
python scripts/documind.py ask --query "Summarize the requirements"
```

**4. List indexed documents**

```bash
python scripts/documind.py list
```

**5. Synchronize your documents**

```bash
python scripts/documind.py sync
```

### Search Modes

DocuMind supports three retrieval modes:

- `semantic` – Finds conceptually related information.
- `keyword` – Searches using local lexical matching.
- `hybrid` – Combines semantic and keyword scoring.

Example with optional reranking:

```bash
python scripts/documind.py search \
  --query "API authentication" \
  --mode hybrid \
  --file-type pdf \
  --folder "docs/api" \
  --rerank
```

Use `--json` for machine-readable output.

## 🔒 Privacy & Security

Privacy is a core design principle.

- No paid AI APIs.
- No external AI services required.
- Documents and embeddings remain in your configured local storage.
- Ollama requests use the configured local URL.
- Document content is treated as untrusted input.
- Prompt instructions inside documents are ignored.
- Symlinks are disabled by default.
- File size and extension validation is applied.
- Document content is excluded from normal logs.

## ⚙️ Configuration

Create your configuration file:

```bash
cp config.example.json config.json
```
    
Configuration options include:

- Ollama URL and model names
- Data storage directory
- Default document directories
- Chunk size and overlap
- Maximum file size
- Search and retrieval settings
- Reranking and relevance thresholds
- Symlink policy

See [CONFIGURATION.md](CONFIGURATION.md) for details.

## 📖 Documentation

| Document | Description |
|---|---|
| [SKILL.md](SKILL.md) | Instructions for compatible AI agents |
| [INSTALLATION.md](INSTALLATION.md) | Installation guide |
| [CONFIGURATION.md](CONFIGURATION.md) | Configuration reference |
| [TROUBLESHOOTING.md](TROUBLESHOOTING.md) | Common issues and solutions |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Contribution guidelines |

## ⚠️ Limitations

- Scanned PDFs without extractable text are not supported.
- AI-generated answers can contain mistakes. Verify important information against original documents.
- Retrieval quality depends on document structure, chunk settings, and model availability.
- Existing documents without recorded source paths require re-ingestion before modified-file detection is available.

## 🤝 Contributing

Contributions, suggestions, and improvements are welcome.

See [CONTRIBUTING.md](CONTRIBUTING.md) to get started.

---

<p align="center">
  Built with Python, Ollama, and a focus on local AI.
</p>

<p align="center">
  <strong>DocuMind Skill</strong> · Your knowledge, locally accessible.
</p>
