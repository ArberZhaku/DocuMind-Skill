# Installation

## Requirements

- Python 3.10 or newer
- Ollama
- Internet access during initial dependency/model download
- Enough local storage for Python dependencies, Ollama models, and the
  DocuMind index

DocuMind itself does not require paid APIs.

## Windows

Open Command Prompt or PowerShell in the `documind-skill` directory and run:

```bat
setup.bat
```

The setup script:

1. Creates `.venv`.
2. Installs `requirements.txt`.
3. Checks for Ollama.
4. Pulls `nomic-embed-text`.
5. Pulls `qwen2.5:3b`.
6. Runs the environment check.

If Python is not on `PATH`, install Python 3.10+ and enable the Python launcher
or add Python to `PATH`.

## Linux

From the `documind-skill` directory:

```sh
sh setup.sh
```

If Python is named differently:

```sh
PYTHON_BIN=python3.11 sh setup.sh
```

## macOS

From the `documind-skill` directory:

```sh
sh setup.sh
```

If Homebrew Python is used:

```sh
PYTHON_BIN=/opt/homebrew/bin/python3 sh setup.sh
```

## Agent Skills installation

The canonical skill is the repository-root `SKILL.md`. The repository also
includes platform discovery wrappers so agents can find the skill when the
repository root is opened.

| Agent | Project discovery path | Personal skill path |
| --- | --- | --- |
| Claude Code | `.claude/skills/documind-skill` | `~/.claude/skills/documind-skill` |
| Cursor | `.agents/skills/documind-skill` | `~/.agents/skills/documind-skill` or `~/.cursor/skills/documind-skill` |
| GitHub Copilot | `.agents/skills/documind-skill` | `~/.agents/skills/documind-skill` or `~/.copilot/skills/documind-skill` |

Project discovery paths are already included in this repository. For a
personal installation, copy the entire `documind-skill` directory to the
appropriate personal skill path. Do not copy only `SKILL.md`; the skill needs
the Python implementation and setup files in the same directory.

After copying, run the platform setup script from the installed directory:

```sh
# Linux/macOS
sh setup.sh
```

```bat
:: Windows
setup.bat
```

The project discovery wrappers load the canonical repository-root `SKILL.md`
and run commands from the repository root. Personal installations load the
canonical `SKILL.md` directly from their skill directory.

## Manual installation

Create a virtual environment:

```sh
python -m venv .venv
```

Activate it:

```sh
# Linux/macOS
source .venv/bin/activate

# Windows
.venv\Scripts\activate
```

Install dependencies:

```sh
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Install Ollama from https://ollama.com/download, then pull models:

```sh
ollama pull nomic-embed-text
ollama pull qwen2.5:3b
```

Check the installation:

```sh
python scripts/documind.py check
```

## Portable layout

Keep the `documind-skill` directory together with:

- `documind/`
- `scripts/`
- `requirements.txt`
- `config.example.json`
- setup scripts

The default `data/` directory is local to the skill. Do not copy a live
ChromaDB directory between incompatible Python/platform environments.

## Updating dependencies

```sh
python -m pip install --upgrade -r requirements.txt
```

## Uninstalling

Remove the `.venv` directory and, if desired, the local `data/` directory.
Removing `data/` deletes the local index and registry.
