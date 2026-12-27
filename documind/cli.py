"""Command-line interface for DocuMind."""

from __future__ import annotations

import argparse
import importlib
import json
import os
import sys
from pathlib import Path
from typing import Any

from .config import SKILL_ROOT, DocuMindConfig, load_config
from .errors import DocuMindError
from .ingestion import IngestionEngine, IngestionResult
from .management import DocumentManager
from .ollama import OllamaClient
from .retrieval import AnswerEngine, SearchEngine
from .storage import DocumentRecord, DocuMindStore


def _add_config_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--config", help="Path to a JSON configuration file.")
    parser.add_argument("--data-dir", help="Local DocuMind data directory.")
    parser.add_argument("--ollama-url", help="Ollama base URL.")
    parser.add_argument("--embedding-model", help="Ollama embedding model.")
    parser.add_argument("--chat-model", help="Ollama chat model.")


def _resolve_override(path: str) -> Path:
    value = Path(path).expanduser()
    if not value.is_absolute():
        value = SKILL_ROOT / value
    return value.resolve()


def _apply_overrides(
    config: DocuMindConfig,
    args: argparse.Namespace,
) -> DocuMindConfig:
    if getattr(args, "data_dir", None):
        config.data_dir = _resolve_override(args.data_dir)
    if getattr(args, "ollama_url", None):
        config.ollama.url = args.ollama_url.rstrip("/")
    if getattr(args, "embedding_model", None):
        config.ollama.embedding_model = args.embedding_model
    if getattr(args, "chat_model", None):
        config.ollama.chat_model = args.chat_model
    return config


def _load(args: argparse.Namespace) -> DocuMindConfig:
    return _apply_overrides(load_config(args.config), args)


def _create_store(config: DocuMindConfig) -> DocuMindStore:
    return DocuMindStore(config.data_dir)


def _create_ollama(config: DocuMindConfig) -> OllamaClient:
    return OllamaClient(
        config.ollama.url,
        config.ollama.timeout_seconds,
    )


def _create_ingestion(
    config: DocuMindConfig,
    store: DocuMindStore,
    ollama: OllamaClient,
    args: argparse.Namespace,
    progress: Any,
) -> IngestionEngine:
    chunk_size = getattr(args, "chunk_size", None)
    chunk_overlap = getattr(args, "chunk_overlap", None)
    max_file_size_mb = getattr(args, "max_file_size_mb", None)
    recursive = getattr(args, "recursive", None)
    auto_reindex = getattr(args, "auto_reindex", None)

    return IngestionEngine(
        store=store,
        ollama=ollama,
        embedding_model=config.ollama.embedding_model,
        chunk_size=(
            chunk_size
            if chunk_size is not None
            else config.ingestion.chunk_size
        ),
        chunk_overlap=(
            chunk_overlap
            if chunk_overlap is not None
            else config.ingestion.chunk_overlap
        ),
        max_file_size_mb=(
            max_file_size_mb
            if max_file_size_mb is not None
            else config.ingestion.max_file_size_mb
        ),
        recursive=(
            recursive
            if recursive is not None
            else config.ingestion.recursive
        ),
        auto_reindex=(
            auto_reindex
            if auto_reindex is not None
            else config.ingestion.auto_reindex
        ),
        allow_symlinks=config.security.allow_symlinks,
        progress=progress,
    )


def _print_json(payload: dict[str, Any]) -> None:
    print(json.dumps(payload, indent=2, ensure_ascii=False))


def _result_payload(result: IngestionResult) -> dict[str, int]:
    return {
        "processed": result.processed,
        "skipped": result.skipped,
        "failed": result.failed,
        "missing": result.missing,
        "pruned": result.pruned,
    }


def ingest_main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Ingest and synchronize documents."
    )
    parser.add_argument(
        "--input",
        action="append",
        help="A document or directory. Repeat for multiple paths.",
    )
    parser.add_argument("--project", help="Project name for metadata.")
    parser.add_argument("--chunk-size", type=int)
    parser.add_argument("--chunk-overlap", type=int)
    parser.add_argument("--max-file-size-mb", type=int)
    recursive = parser.add_mutually_exclusive_group()
    recursive.add_argument(
        "--recursive",
        dest="recursive",
        action="store_true",
    )
    recursive.add_argument(
        "--no-recursive",
        dest="recursive",
        action="store_false",
    )
    parser.set_defaults(recursive=None)
    reindex = parser.add_mutually_exclusive_group()
    reindex.add_argument(
        "--auto-reindex",
        dest="auto_reindex",
        action="store_true",
    )
    reindex.add_argument(
        "--no-reindex",
        dest="auto_reindex",
        action="store_false",
    )
    parser.set_defaults(auto_reindex=None)
    parser.add_argument(
        "--prune-missing",
        action="store_true",
        help="Delete index entries whose source files disappeared.",
    )
    parser.add_argument("--json", action="store_true")
    _add_config_args(parser)
    args = parser.parse_args(argv)

    try:
        config = _load(args)
        input_values = args.input or [
            str(path) for path in config.document_dirs
        ]
        if not input_values:
            parser.error(
                "Use --input or configure document_dirs in config.json."
            )

        store = _create_store(config)
        ollama = _create_ollama(config)
        messages: list[str] = []

        def progress(message: str) -> None:
            if args.json:
                messages.append(message)
            else:
                print(message)

        engine = _create_ingestion(
            config,
            store,
            ollama,
            args,
            progress,
        )
        result = engine.ingest_paths(
            [Path(value).expanduser() for value in input_values],
            project=args.project,
            prune_missing=args.prune_missing,
        )

        if args.json:
            _print_json({
                "status": "ok" if result.failed == 0 else "partial",
                "messages": messages,
                "summary": _result_payload(result),
            })
        else:
            print("\nIngestion complete.")
            print(
                f"Processed: {result.processed}, "
                f"Skipped: {result.skipped}, "
                f"Failed: {result.failed}, "
                f"Missing: {result.missing}, "
                f"Pruned: {result.pruned}"
            )
        return 0 if result.failed == 0 else 1
    except (DocuMindError, OSError, ValueError) as error:
        print(f"DocuMind failed: {error}", file=sys.stderr)
        return 1


def _add_search_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--query", required=True)
    parser.add_argument("--top-k", type=int)
    parser.add_argument(
        "--mode",
        choices=["semantic", "keyword", "hybrid"],
    )
    parser.add_argument(
        "--filename",
        "--file",
        dest="filename",
        help="Exact filename or glob pattern.",
    )
    parser.add_argument("--file-type", help="File extension, such as pdf.")
    parser.add_argument("--folder", help="Folder path or prefix.")
    parser.add_argument("--project", help="Project name.")
    parser.add_argument("--min-relevance", type=float)
    rerank = parser.add_mutually_exclusive_group()
    rerank.add_argument(
        "--rerank",
        dest="rerank",
        action="store_true",
    )
    rerank.add_argument(
        "--no-rerank",
        dest="rerank",
        action="store_false",
    )
    parser.set_defaults(rerank=None)
    parser.add_argument("--json", action="store_true")
    _add_config_args(parser)


def _create_search_engine(
    config: DocuMindConfig,
    store: DocuMindStore,
    ollama: OllamaClient,
    args: argparse.Namespace,
) -> SearchEngine:
    settings = config.retrieval
    if getattr(args, "mode", None):
        settings.mode = args.mode
    if getattr(args, "rerank", None) is not None:
        settings.rerank = args.rerank
    if getattr(args, "min_relevance", None) is not None:
        settings.min_relevance = args.min_relevance
    return SearchEngine(
        store,
        ollama,
        config.ollama.embedding_model,
        settings,
    )


def search_main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Search indexed DocuMind documents."
    )
    _add_search_args(parser)
    args = parser.parse_args(argv)

    try:
        config = _load(args)
        store = _create_store(config)
        ollama = _create_ollama(config)
        engine = _create_search_engine(config, store, ollama, args)
        results = engine.search(
            args.query,
            top_k=args.top_k,
            mode=args.mode,
            filename=args.filename,
            file_type=args.file_type,
            folder=args.folder,
            project=args.project,
            rerank=args.rerank,
            min_relevance=args.min_relevance,
        )

        if args.json:
            _print_json({
                "query": args.query,
                "results_found": len(results),
                "results": [result.to_dict() for result in results],
            })
        else:
            print(f"\nSearch results for: {args.query}")
            if not results:
                print("No relevant document content found.")
            for index, result in enumerate(results, start=1):
                print(f"\nResult {index}")
                print(f"File: {result.filename}")
                print(f"Location: {result.page}")
                print(f"Score: {result.score:.4f}")
                print("-" * 60)
                print(result.text)
        return 0
    except (DocuMindError, OSError, ValueError) as error:
        print(f"DocuMind failed: {error}", file=sys.stderr)
        return 1


def ask_main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Ask a grounded question about indexed documents."
    )
    _add_search_args(parser)
    parser.add_argument(
        "--no-relevance-check",
        action="store_true",
        help="Skip the separate relevance check.",
    )
    args = parser.parse_args(argv)

    try:
        config = _load(args)
        store = _create_store(config)
        ollama = _create_ollama(config)
        search_engine = _create_search_engine(config, store, ollama, args)
        results = search_engine.search(
            args.query,
            top_k=args.top_k,
            mode=args.mode,
            filename=args.filename,
            file_type=args.file_type,
            folder=args.folder,
            project=args.project,
            rerank=args.rerank,
            min_relevance=args.min_relevance,
        )
        answer_engine = AnswerEngine(ollama, config.ollama.chat_model)
        answer = answer_engine.answer(
            args.query,
            results,
            check_relevance=not args.no_relevance_check,
        )

        if args.json:
            _print_json({
                "query": args.query,
                "answer": answer.answer,
                "relevant": answer.relevant,
                "sources": [source.to_dict() for source in answer.sources],
                "invalid_citations": answer.invalid_citations,
            })
        else:
            print("\nDOCUMIND ANSWER")
            print("=" * 60)
            print(answer.answer)
            if answer.sources:
                print("\nSOURCES")
                print("=" * 60)
                for source in answer.sources:
                    print(
                        f"[{source.number}] {source.filename} "
                        f"(Location {source.page})"
                    )
            if answer.invalid_citations:
                print(
                    "\nRemoved invalid citation numbers: "
                    + ", ".join(str(number) for number in answer.invalid_citations)
                )
        return 0
    except (DocuMindError, OSError, ValueError) as error:
        print(f"DocuMind failed: {error}", file=sys.stderr)
        return 1


def _record_to_dict(record: DocumentRecord) -> dict[str, Any]:
    return {
        "document_id": record.document_id,
        "filename": record.filename,
        "file_type": record.file_type,
        "source_path": record.source_path,
        "project": record.project,
        "folder": record.folder,
        "file_size": record.file_size,
        "chunk_count": record.chunk_count,
        "modified_at": record.modified_at,
        "indexed_at": record.indexed_at,
        "status": record.status,
    }


def manage_main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="List, delete, and synchronize indexed documents."
    )
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--list", action="store_true")
    action.add_argument("--delete", metavar="DOCUMENT_ID_OR_FILENAME")
    action.add_argument("--sync", action="store_true")
    parser.add_argument(
        "--prune-missing",
        action="store_true",
        help="Delete entries whose source files disappeared.",
    )
    parser.add_argument("--json", action="store_true")
    _add_config_args(parser)
    parser.add_argument("--chunk-size", type=int)
    parser.add_argument("--chunk-overlap", type=int)
    parser.add_argument("--max-file-size-mb", type=int)
    parser.add_argument("--no-reindex", action="store_true")
    args = parser.parse_args(argv)

    try:
        config = _load(args)
        store = _create_store(config)
        ollama = _create_ollama(config)
        if args.no_reindex:
            config.ingestion.auto_reindex = False
        engine = _create_ingestion(
            config,
            store,
            ollama,
            args,
            print,
        )
        manager = DocumentManager(store, engine)

        if args.list:
            records = manager.list_documents()
            if args.json:
                _print_json({
                    "documents": [_record_to_dict(record) for record in records],
                    "count": len(records),
                })
            else:
                print(
                    "DOCUMENT ID  FILE TYPE  CHUNKS  STATUS  FILENAME"
                )
                for record in records:
                    print(
                        f"{record.document_id:<12} "
                        f"{record.file_type:<9} "
                        f"{record.chunk_count:<6} "
                        f"{record.status:<7} "
                        f"{record.filename}"
                    )
            return 0

        if args.delete:
            record, deleted_chunks = manager.delete(args.delete)
            payload = {
                "deleted": _record_to_dict(record),
                "chunks_deleted": deleted_chunks,
            }
            if args.json:
                _print_json(payload)
            else:
                print(
                    f"Deleted {record.filename} "
                    f"({deleted_chunks} chunk(s))."
                )
            return 0

        result = manager.sync_all(prune_missing=args.prune_missing)
        if args.json:
            _print_json({
                "status": "ok" if result.failed == 0 else "partial",
                "summary": _result_payload(result),
            })
        else:
            print(
                f"Processed: {result.processed}, "
                f"Skipped: {result.skipped}, "
                f"Failed: {result.failed}, "
                f"Missing: {result.missing}, "
                f"Pruned: {result.pruned}"
            )
        return 0 if result.failed == 0 else 1
    except (DocuMindError, OSError, ValueError) as error:
        print(f"DocuMind failed: {error}", file=sys.stderr)
        return 1


def check_main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check DocuMind dependencies and local Ollama."
    )
    _add_config_args(parser)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    try:
        config = _load(args)
        errors = []
        dependencies = {}
        required_modules = [
            "chromadb",
            "httpx",
            "docx",
            "openpyxl",
            "pptx",
            "pypdf",
        ]
        for module_name in required_modules:
            try:
                importlib.import_module(module_name)
                dependencies[module_name] = "ok"
            except ImportError as error:
                dependencies[module_name] = "missing"
                errors.append(f"Missing dependency: {module_name}: {error}")

        config.data_dir.mkdir(parents=True, exist_ok=True)
        writable = os.access(config.data_dir, os.W_OK)
        if not writable:
            errors.append(
                f"Data directory is not writable: {config.data_dir}"
            )

        ollama = _create_ollama(config)
        missing_models = []
        try:
            missing_models = ollama.missing_models([
                config.ollama.embedding_model,
                config.ollama.chat_model,
            ])
            if missing_models:
                errors.append(
                    "Missing Ollama models: " + ", ".join(missing_models)
                )
        except DocuMindError as error:
            errors.append(str(error))

        payload = {
            "python": ".".join(str(value) for value in sys.version_info[:3]),
            "config": str(config.config_path),
            "data_dir": str(config.data_dir),
            "data_dir_writable": writable,
            "dependencies": dependencies,
            "ollama_url": config.ollama.url,
            "embedding_model": config.ollama.embedding_model,
            "chat_model": config.ollama.chat_model,
            "missing_models": missing_models,
            "errors": errors,
        }

        if args.json:
            _print_json(payload)
        else:
            print(f"Python: {payload['python']}")
            print(f"Config: {payload['config']}")
            print(f"Data directory: {payload['data_dir']}")
            print(
                "Data directory writable: "
                + ("yes" if writable else "no")
            )
            for name, status in dependencies.items():
                print(f"{name}: {status}")
            print(f"Ollama URL: {config.ollama.url}")
            if missing_models:
                print(
                    "Missing models: " + ", ".join(missing_models)
                )
            if errors:
                print("Errors:")
                for error in errors:
                    print(f"- {error}")
            else:
                print("DocuMind environment check passed.")
        return 0 if not errors else 1
    except (DocuMindError, OSError, ValueError) as error:
        print(f"DocuMind failed: {error}", file=sys.stderr)
        return 1


def unified_main(argv: list[str] | None = None) -> int:
    """Dispatch the unified documind CLI."""

    arguments = list(sys.argv[1:] if argv is None else argv)
    if not arguments:
        print(
            "Usage: python scripts/documind.py "
            "{ingest|search|ask|list|delete|sync|check} ..."
        )
        return 1

    command, remaining = arguments[0], arguments[1:]
    handlers = {
        "ingest": ingest_main,
        "search": search_main,
        "ask": ask_main,
        "list": manage_main,
        "delete": manage_main,
        "sync": manage_main,
        "check": check_main,
    }
    handler = handlers.get(command)
    if handler is None:
        print(f"Unknown command: {command}", file=sys.stderr)
        return 1

    if command == "list":
        remaining = ["--list", *remaining]
    elif command == "delete":
        if not remaining:
            print("delete requires a document ID or filename.", file=sys.stderr)
            return 1
        remaining = ["--delete", remaining[0], *remaining[1:]]
    elif command == "sync":
        remaining = ["--sync", *remaining]
    return handler(remaining)
