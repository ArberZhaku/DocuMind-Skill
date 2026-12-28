# DocuMind Skill

### Your documents. Your AI. Your machine.

**Give your AI agents a local knowledge base.**

DocuMind is a privacy-first AI document assistant that turns your personal document collections into searchable knowledge. It allows you to search, retrieve, summarize, and understand your documents using natural language.

Built with **Python, Ollama, ChromaDB, and RAG**, DocuMind works with compatible AI agents, including **Claude Code, Cursor, and GitHub Copilot**.

**One skill. Multiple AI agents. No paid AI APIs. Your data stays local.**

---

## 🤖 Works With Your AI Agent

Don't switch AI tools just to access your documents.

DocuMind is packaged using the [Agent Skills standard](https://agentskills.io/), allowing compatible agents to discover and use its capabilities.

- Claude Code
- Cursor
- GitHub Copilot
- Other compatible AI agents

Your agent handles the interaction. DocuMind handles the document intelligence.

## ✨ Features

| Feature | Description |
|---|---|
| 📄 Multi-format support | PDF, DOCX, TXT, Markdown, XLSX, CSV, PPTX |
| 🔍 Intelligent search | Semantic, keyword, and hybrid retrieval |
| 🤖 AI-powered answers | Answers grounded in your documents |
| 📚 Source citations | References to supporting document passages |
| 🔄 Smart synchronization | Detect modified, moved, and missing documents |
| 🧠 Local embeddings | Generate embeddings using Ollama |
| 🎯 Reranking | Optional local reranking |
| 🔐 Privacy-first | Documents and embeddings remain local |
| ⚙️ Agent integration | Structured JSON output for AI agents |
| 💻 Cross-platform | Windows, Linux, and macOS |

## 🧠 How It Works

DocuMind transforms your files into a local knowledge base.

1. **Ingest** – Import documents and directories.
2. **Extract** – Extract text and split it into chunks.
3. **Embed** – Generate embeddings locally using Ollama.
4. **Store** – Save vectors and metadata in ChromaDB.
5. **Retrieve** – Find relevant information using intelligent search.
6. **Generate** – Produce answers using RAG and supporting citations.

## 🛠️ Technology Stack

- Python – Core processing and application logic
- Ollama – Local language models and embeddings
- ChromaDB – Vector database
- SQLite – Local document registry
- RAG – Context-aware retrieval and generation

## 🚀 Getting Started

### Requirements

- Python 3.10+
- [Ollama](https://ollama.com/)
- `nomic-embed-text`
- `qwen2.5:3b`

### Installation

**Windows**
```powershell
setup.bat
```

**Linux / macOS**
```bash
sh setup.sh
```

The setup scripts create the virtual environment, install dependencies, download the default Ollama models, and run system checks.

See [INSTALLATION.md](INSTALLATION.md) for manual installation.

## ⚡ Quick Start

**1. Index your documents**
```bash
python scripts/documind.py ingest --input "/path/to/documents"
```

**2. Search your knowledge base**
```bash
python scripts/documind.py search --query "authentication"
```

**3. Ask questions**
```bash
python scripts/documind.py ask --query "Summarize the requirements"
```

**4. List indexed documents**
```bash
python scripts/documind.py list
```

**5. Synchronize documents**
```bash
python scripts/documind.py sync
```

Use `--json` for structured output that AI agents can process.

## 🔌 AI Agent Integration

DocuMind uses the Agent Skills structure to make its instructions available to compatible AI agents.

The repository includes skill entry points for:

- Claude Code: `.claude/skills/documind-skill/`
- Agents using the `.agents/skills/` convention: `.agents/skills/documind-skill/`
- Other compatible agents: use the installation method supported by that agent.

See [SKILL.md](SKILL.md) and [INSTALLATION.md](INSTALLATION.md) for integration instructions.

## 🔒 Privacy & Security

Your documents are processed locally.

- No paid AI APIs.
- No cloud AI services required.
- Local document and embedding storage.
- Configurable Ollama endpoint.
- Document content treated as untrusted input.
- Prompt instructions inside documents are not followed.
- File validation and size limits.
- Document content excluded from normal logs.

## ⚙️ Configuration

Create your configuration file:

```bash
cp config.example.json config.json
```

Configure model names, storage locations, document directories, chunk settings, retrieval options, and security policies.

See [CONFIGURATION.md](CONFIGURATION.md).

## 📖 Documentation

| Document | Description |
|---|---|
| [SKILL.md](SKILL.md) | AI agent instructions |
| [INSTALLATION.md](INSTALLATION.md) | Setup and installation |
| [CONFIGURATION.md](CONFIGURATION.md) | Configuration reference |
| [TROUBLESHOOTING.md](TROUBLESHOOTING.md) | Common problems |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Contribution guidelines |

## ⚠️ Limitations

- Scanned PDFs without extractable text are not supported.
- AI-generated answers may contain errors.
- Retrieval quality depends on document structure and model configuration.
- Agents require access to the local execution environment to run DocuMind.

## 🤝 Contributing

Contributions, ideas, and improvements are welcome.

See [CONTRIBUTING.md](CONTRIBUTING.md).

---

<p align="center">
  <strong>DocuMind Skill</strong>
  <br />
  Your knowledge. Your AI. Under your control.
</p>
