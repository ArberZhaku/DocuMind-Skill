# Troubleshooting

## Ollama cannot be reached

Check:

```sh
ollama list
python scripts/documind.py check
```

Make sure Ollama is running and `ollama.url` is correct. The default URL is
`http://localhost:11434`.

## Models are missing

Pull the defaults:

```sh
ollama pull nomic-embed-text
ollama pull qwen2.5:3b
```

If custom models are configured, pull those model names instead.

## Dependency import errors

Reinstall dependencies in the skill virtual environment:

```sh
.venv/bin/python -m pip install -r requirements.txt
```

Windows:

```bat
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Run:

```sh
python scripts/documind.py check
```

## No supported documents found

Confirm:

- The path exists.
- The file extension is supported.
- Recursive mode is enabled for nested directories.
- The file is not a symlink when symlinks are disabled.

## A file exceeds the size limit

Increase `ingestion.max_file_size_mb` in `config.json`, or use
`--max-file-size-mb`.

Keep the limit reasonable to avoid excessive memory use.

## A modified file is not re-indexed

Use `documind.py sync`, or run ingest with `--input` for the source file or
folder. Re-indexing is enabled by default.

Existing records created before source-path tracking may not know their source
location. Re-ingest those documents from their source path.

## A moved file is not recognized

Ingest the moved file. DocuMind compares the SHA-256 content hash and updates
the source path if the content already exists.

## A deleted source is still listed

Run:

```sh
python scripts/documind.py sync
```

This marks missing sources. To remove their chunks and registry entries:

```sh
python scripts/documind.py sync --prune-missing
```

## Search returns no relevant content

Try:

- Hybrid mode.
- A shorter or more specific query.
- `--rerank`.
- A lower `--min-relevance`.
- A wider `--top-k`.
- Removing filename, file-type, folder, or project filters.

## Answer citations were removed

DocuMind removes citations that do not refer to source numbers in the retrieved
context. This is a safety measure against fabricated citations.

If this happens often:

- Use a larger `--top-k`.
- Use a more specific question.
- Confirm the document was indexed.
- Confirm the retrieved context contains the requested information.

## Configuration is ignored

DocuMind loads `config.json` if present, otherwise `config.example.json`.
Use `--config` to specify another file explicitly.

## Database or collection errors

Do not delete `data/chroma` without backing it up. Check that the data directory
is writable and that no other process is using the collection.

## OCR is not available

DocuMind intentionally does not perform OCR. Scanned PDFs need extractable text
or a separate OCR workflow before ingestion.
