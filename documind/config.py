"""Configuration loading and validation."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .errors import ConfigurationError


SKILL_ROOT = Path(__file__).resolve().parent.parent

DEFAULT_CONFIG: dict[str, Any] = {
    "data_dir": "data",
    "document_dirs": [],
    "ollama": {
        "url": "http://localhost:11434",
        "embedding_model": "nomic-embed-text",
        "chat_model": "qwen2.5:3b",
        "timeout_seconds": 120,
    },
    "ingestion": {
        "chunk_size": 1000,
        "chunk_overlap": 200,
        "max_file_size_mb": 20,
        "recursive": True,
        "auto_reindex": True,
    },
    "retrieval": {
        "top_k": 5,
        "mode": "hybrid",
        "semantic_weight": 0.7,
        "keyword_weight": 0.3,
        "rerank": False,
        "min_relevance": 0.10,
    },
    "security": {
        "allow_symlinks": False,
    },
}


@dataclass
class OllamaSettings:
    url: str
    embedding_model: str
    chat_model: str
    timeout_seconds: float


@dataclass
class IngestionSettings:
    chunk_size: int
    chunk_overlap: int
    max_file_size_mb: int
    recursive: bool
    auto_reindex: bool


@dataclass
class RetrievalSettings:
    top_k: int
    mode: str
    semantic_weight: float
    keyword_weight: float
    rerank: bool
    min_relevance: float


@dataclass
class SecuritySettings:
    allow_symlinks: bool


@dataclass
class DocuMindConfig:
    data_dir: Path
    document_dirs: list[Path]
    ollama: OllamaSettings
    ingestion: IngestionSettings
    retrieval: RetrievalSettings
    security: SecuritySettings
    config_path: Path
    raw: dict[str, Any] = field(default_factory=dict)


def _merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def _resolve_path(value: str, root: Path) -> Path:
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = root / path
    return path.resolve()


def _read_json(path: Path) -> dict[str, Any]:
    try:
        with path.open("r", encoding="utf-8") as file:
            value = json.load(file)
    except FileNotFoundError as error:
        raise ConfigurationError(f"Configuration file not found: {path}") from error
    except json.JSONDecodeError as error:
        raise ConfigurationError(
            f"Configuration file is not valid JSON: {path}: {error}"
        ) from error

    if not isinstance(value, dict):
        raise ConfigurationError(
            f"Configuration root must be a JSON object: {path}"
        )
    return value


def _validate_config(raw: dict[str, Any]) -> None:
    for section in ("ollama", "ingestion", "retrieval", "security"):
        if not isinstance(raw.get(section), dict):
            raise ConfigurationError(
                f"Configuration section '{section}' must be an object."
            )
    if not isinstance(raw.get("document_dirs"), list):
        raise ConfigurationError("document_dirs must be an array.")
    if not all(isinstance(value, str) for value in raw["document_dirs"]):
        raise ConfigurationError(
            "Every document_dirs entry must be a string."
        )
    if not isinstance(raw.get("data_dir"), str):
        raise ConfigurationError("data_dir must be a string.")
    if not isinstance(raw["ollama"].get("url"), str):
        raise ConfigurationError("ollama.url must be a string.")
    if not isinstance(raw["ollama"].get("embedding_model"), str):
        raise ConfigurationError("ollama.embedding_model must be a string.")
    if not isinstance(raw["ollama"].get("chat_model"), str):
        raise ConfigurationError("ollama.chat_model must be a string.")

    ingestion = raw["ingestion"]
    retrieval = raw["retrieval"]

    if ingestion["chunk_size"] <= 0:
        raise ConfigurationError("ingestion.chunk_size must be positive.")
    if ingestion["chunk_overlap"] < 0:
        raise ConfigurationError("ingestion.chunk_overlap cannot be negative.")
    if ingestion["chunk_overlap"] >= ingestion["chunk_size"]:
        raise ConfigurationError(
            "ingestion.chunk_overlap must be smaller than chunk_size."
        )
    if ingestion["max_file_size_mb"] <= 0:
        raise ConfigurationError("ingestion.max_file_size_mb must be positive.")
    if retrieval["top_k"] <= 0:
        raise ConfigurationError("retrieval.top_k must be positive.")
    if retrieval["mode"] not in {"semantic", "keyword", "hybrid"}:
        raise ConfigurationError(
            "retrieval.mode must be semantic, keyword, or hybrid."
        )
    if retrieval["semantic_weight"] < 0 or retrieval["keyword_weight"] < 0:
        raise ConfigurationError("Retrieval weights cannot be negative.")
    if retrieval["semantic_weight"] + retrieval["keyword_weight"] <= 0:
        raise ConfigurationError("Retrieval weights cannot both be zero.")
    if not 0 <= retrieval["min_relevance"] <= 1:
        raise ConfigurationError(
            "retrieval.min_relevance must be between 0 and 1."
        )


def load_config(config_path: str | Path | None = None) -> DocuMindConfig:
    """Load configuration with environment overrides and portable defaults."""

    if config_path is not None:
        path = Path(config_path).expanduser()
        if not path.is_absolute():
            path = SKILL_ROOT / path
        path = path.resolve()
    else:
        configured = os.getenv("DOCUMIND_CONFIG")
        if configured:
            path = Path(configured).expanduser().resolve()
        else:
            local_config = SKILL_ROOT / "config.json"
            example_config = SKILL_ROOT / "config.example.json"
            path = local_config if local_config.exists() else example_config

    raw = _merge(DEFAULT_CONFIG, _read_json(path))

    data_dir = os.getenv("DOCUMIND_DATA_DIR", raw["data_dir"])
    ollama_url = os.getenv("DOCUMIND_OLLAMA_URL", raw["ollama"]["url"])
    embedding_model = os.getenv(
        "DOCUMIND_EMBEDDING_MODEL",
        raw["ollama"]["embedding_model"],
    )
    chat_model = os.getenv(
        "DOCUMIND_CHAT_MODEL",
        raw["ollama"]["chat_model"],
    )

    raw["data_dir"] = data_dir
    raw["ollama"]["url"] = ollama_url.rstrip("/")
    raw["ollama"]["embedding_model"] = embedding_model
    raw["ollama"]["chat_model"] = chat_model

    _validate_config(raw)

    document_dirs = [
        _resolve_path(str(directory), SKILL_ROOT)
        for directory in raw["document_dirs"]
    ]

    return DocuMindConfig(
        data_dir=_resolve_path(str(data_dir), SKILL_ROOT),
        document_dirs=document_dirs,
        ollama=OllamaSettings(
            url=raw["ollama"]["url"],
            embedding_model=raw["ollama"]["embedding_model"],
            chat_model=raw["ollama"]["chat_model"],
            timeout_seconds=float(raw["ollama"]["timeout_seconds"]),
        ),
        ingestion=IngestionSettings(
            chunk_size=int(raw["ingestion"]["chunk_size"]),
            chunk_overlap=int(raw["ingestion"]["chunk_overlap"]),
            max_file_size_mb=int(raw["ingestion"]["max_file_size_mb"]),
            recursive=bool(raw["ingestion"]["recursive"]),
            auto_reindex=bool(raw["ingestion"]["auto_reindex"]),
        ),
        retrieval=RetrievalSettings(
            top_k=int(raw["retrieval"]["top_k"]),
            mode=str(raw["retrieval"]["mode"]),
            semantic_weight=float(raw["retrieval"]["semantic_weight"]),
            keyword_weight=float(raw["retrieval"]["keyword_weight"]),
            rerank=bool(raw["retrieval"]["rerank"]),
            min_relevance=float(raw["retrieval"]["min_relevance"]),
        ),
        security=SecuritySettings(
            allow_symlinks=bool(raw["security"]["allow_symlinks"]),
        ),
        config_path=path,
        raw=raw,
    )
