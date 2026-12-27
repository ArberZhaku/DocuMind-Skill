# Configuration

DocuMind loads `config.json` when present. Otherwise it loads
`config.example.json`.

Create a local configuration:

```sh
cp config.example.json config.json
```

`config.json` is ignored by Git.

## Example

```json
{
  "data_dir": "data",
  "document_dirs": [],
  "ollama": {
    "url": "http://localhost:11434",
    "embedding_model": "nomic-embed-text",
    "chat_model": "qwen2.5:3b",
    "timeout_seconds": 120
  },
  "ingestion": {
    "chunk_size": 1000,
    "chunk_overlap": 200,
    "max_file_size_mb": 20,
    "recursive": true,
    "auto_reindex": true
  },
  "retrieval": {
    "top_k": 5,
    "mode": "hybrid",
    "semantic_weight": 0.7,
    "keyword_weight": 0.3,
    "rerank": false,
    "min_relevance": 0.10
  },
  "security": {
    "allow_symlinks": false
  }
}
```

## Configuration fields

### `data_dir`

Directory for ChromaDB and the SQLite document registry. Relative paths are
resolved from the skill directory.

### `document_dirs`

Default paths used by `ingest` when `--input` is omitted.

### `ollama`

- `url`: Ollama base URL.
- `embedding_model`: model used for embeddings.
- `chat_model`: model used for relevance checks and answers.
- `timeout_seconds`: request timeout.

### `ingestion`

- `chunk_size`: target characters per chunk.
- `chunk_overlap`: overlapping characters between chunks.
- `max_file_size_mb`: maximum source file size.
- `recursive`: recurse into directories.
- `auto_reindex`: re-index changed source files.

### `retrieval`

- `top_k`: default number of retrieved chunks.
- `mode`: `semantic`, `keyword`, or `hybrid`.
- `semantic_weight`: hybrid semantic weight.
- `keyword_weight`: hybrid keyword weight.
- `rerank`: enable local reranking.
- `min_relevance`: minimum score for returned results.

### `security`

- `allow_symlinks`: enable symlink input. Disabled by default.

## CLI overrides

```sh
python scripts/documind.py search \
  --query "authentication" \
  --config "config.json" \
  --data-dir "data" \
  --ollama-url "http://localhost:11434" \
  --embedding-model "nomic-embed-text" \
  --chat-model "qwen2.5:3b"
```

Search-specific overrides include:

- `--top-k`
- `--mode`
- `--rerank` / `--no-rerank`
- `--min-relevance`
- `--filename`
- `--file-type`
- `--folder`
- `--project`

Ingestion-specific overrides include:

- `--chunk-size`
- `--chunk-overlap`
- `--max-file-size-mb`
- `--recursive` / `--no-recursive`
- `--no-reindex`
- `--prune-missing`

## Environment variables

- `DOCUMIND_CONFIG`
- `DOCUMIND_DATA_DIR`
- `DOCUMIND_OLLAMA_URL`
- `DOCUMIND_EMBEDDING_MODEL`
- `DOCUMIND_CHAT_MODEL`

Environment variables override the JSON configuration.
