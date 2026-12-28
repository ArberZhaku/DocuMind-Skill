## 📖 How to Use DocuMind Skill

Follow these steps to get DocuMind running on your machine.

### 1. Clone the Repository

```bash
git clone https://github.com/ArberZhaku/DocuMind-Skill.git
cd DocuMind-Skill
```

### 2. Install Dependencies

**Windows:**

```powershell
setup.bat
```

**Linux / macOS:**

```bash
sh setup.sh
```

The setup script creates a Python virtual environment, installs the required dependencies, downloads the default Ollama models, and checks the installation.

### 3. Add Your Documents

Place your PDF, DOCX, TXT, Markdown, XLSX, CSV, or PPTX files in a folder on your computer.

Then index that folder:

**Windows:**

```powershell
.venv\Scripts\python.exe scripts\documind.py ingest --input "C:\path\to\documents"
```

**Linux / macOS:**

```bash
.venv/bin/python scripts/documind.py ingest --input "/path/to/documents"
```

### 4. Ask Questions About Your Documents

Once your documents are indexed, you can ask questions directly from the command line.

```bash
python scripts/documind.py ask --query "Summarize my documents"
```

Other examples:

```bash
python scripts/documind.py ask --query "What technical skills are mentioned?"
python scripts/documind.py ask --query "Find the project requirements"
python scripts/documind.py search --query "authentication"
```

### 5. Use It With a Compatible AI Agent (Optional)

DocuMind Skill also includes `SKILL.md`, which provides instructions for compatible AI agents to interact with the document assistant.

To use it:

1. Open `SKILL.md` in the repository.
2. Follow your AI agent's instructions for installing or importing custom skills.
3. Make sure the agent has permission to access your local terminal and DocuMind project.
4. Ask the agent questions about your indexed documents.

For example:

> Find all the technical requirements mentioned in my documents and summarize them with source citations.

The AI agent can follow the skill instructions and use DocuMind's existing commands to retrieve relevant information.

**Note:** AI agent integration depends on the platform's custom-skill support and local execution capabilities. Installing DocuMind alone does not automatically connect it to an AI chatbot.

### 6. Manage Your Documents

```bash
python scripts/documind.py list
python scripts/documind.py sync
python scripts/documind.py delete DOCUMENT_ID
```

For advanced commands and configuration, see the [documentation](#-documentation).
