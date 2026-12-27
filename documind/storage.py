"""ChromaDB and SQLite storage for DocuMind."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import chromadb

from .errors import IndexError


COLLECTION_NAME = "documind_documents"


@dataclass
class DocumentRecord:
    document_id: str
    document_hash: str
    filename: str
    file_type: str
    source_path: str | None
    project: str | None
    folder: str | None
    file_size: int
    chunk_count: int
    modified_at: str | None
    indexed_at: str
    status: str = "indexed"
    last_error: str | None = None


class DocuMindStore:
    """Manage the Chroma collection and document registry."""

    def __init__(
        self,
        data_dir: Path,
        collection_name: str = COLLECTION_NAME,
    ) -> None:
        self.data_dir = data_dir.resolve()
        self.chroma_dir = self.data_dir / "chroma"
        self.registry_path = self.data_dir / "documents.sqlite3"
        self.collection_name = collection_name
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self._registry = sqlite3.connect(str(self.registry_path))
        self._registry.row_factory = sqlite3.Row
        self._init_registry()

        try:
            self.chroma = chromadb.PersistentClient(path=str(self.chroma_dir))
            self.collection = self.chroma.get_or_create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"},
            )
        except Exception as error:
            raise IndexError(
                f"Could not open the DocuMind index at {self.chroma_dir}: {error}"
            ) from error

    def _init_registry(self) -> None:
        self._registry.executescript(
            """
            CREATE TABLE IF NOT EXISTS documents (
                document_id TEXT PRIMARY KEY,
                document_hash TEXT NOT NULL UNIQUE,
                filename TEXT NOT NULL,
                file_type TEXT NOT NULL,
                source_path TEXT,
                project TEXT,
                folder TEXT,
                file_size INTEGER NOT NULL DEFAULT 0,
                chunk_count INTEGER NOT NULL DEFAULT 0,
                modified_at TEXT,
                indexed_at TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'indexed',
                last_error TEXT
            );
            CREATE INDEX IF NOT EXISTS idx_documents_source_path
                ON documents(source_path);
            CREATE INDEX IF NOT EXISTS idx_documents_filename
                ON documents(filename);
            """
        )
        self._registry.commit()

    def sync_registry_from_collection(self) -> None:
        """Import metadata for documents indexed by older versions."""

        try:
            result = self.collection.get(
                include=["documents", "metadatas"],
            )
        except Exception as error:
            raise IndexError(
                f"Could not read the document collection: {error}"
            ) from error

        ids = result.get("ids", [])
        metadatas = result.get("metadatas", [])
        counts: dict[str, int] = {}
        metadata_by_id: dict[str, dict[str, Any]] = {}

        for chunk_id, metadata in zip(ids, metadatas):
            if not isinstance(metadata, dict):
                continue
            document_id = str(metadata.get("document_id", chunk_id.split("_")[0]))
            counts[document_id] = counts.get(document_id, 0) + 1
            metadata_by_id.setdefault(document_id, metadata)

        for document_id, metadata in metadata_by_id.items():
            document_hash = str(metadata.get("document_hash", document_id))
            filename = str(metadata.get("filename", document_id))
            file_type = str(metadata.get("file_type", ""))
            source_path = metadata.get("source_path")
            project = metadata.get("project")
            folder = metadata.get("folder")
            modified_at = metadata.get("modified_at")
            indexed_at = metadata.get("indexed_at")
            file_size = metadata.get("file_size", 0)

            self._registry.execute(
                """
                INSERT INTO documents (
                    document_id, document_hash, filename, file_type,
                    source_path, project, folder, file_size, chunk_count,
                    modified_at, indexed_at, status, last_error
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'indexed', NULL)
                ON CONFLICT(document_id) DO UPDATE SET
                    document_hash = excluded.document_hash,
                    filename = excluded.filename,
                    file_type = excluded.file_type,
                    source_path = COALESCE(excluded.source_path, documents.source_path),
                    project = COALESCE(excluded.project, documents.project),
                    folder = COALESCE(excluded.folder, documents.folder),
                    file_size = CASE WHEN excluded.file_size > 0
                        THEN excluded.file_size ELSE documents.file_size END,
                    chunk_count = excluded.chunk_count,
                    modified_at = COALESCE(excluded.modified_at, documents.modified_at),
                    indexed_at = COALESCE(excluded.indexed_at, documents.indexed_at),
                    status = CASE WHEN documents.status = 'missing'
                        THEN 'missing' ELSE 'indexed' END
                """,
                (
                    document_id,
                    document_hash,
                    filename,
                    file_type,
                    str(source_path) if source_path else None,
                    str(project) if project else None,
                    str(folder) if folder else None,
                    int(file_size) if isinstance(file_size, (int, float)) else 0,
                    counts[document_id],
                    str(modified_at) if modified_at else None,
                    str(indexed_at) if indexed_at else "",
                ),
            )
        self._registry.commit()

    def _record_from_row(self, row: sqlite3.Row) -> DocumentRecord:
        return DocumentRecord(
            document_id=row["document_id"],
            document_hash=row["document_hash"],
            filename=row["filename"],
            file_type=row["file_type"],
            source_path=row["source_path"],
            project=row["project"],
            folder=row["folder"],
            file_size=row["file_size"],
            chunk_count=row["chunk_count"],
            modified_at=row["modified_at"],
            indexed_at=row["indexed_at"],
            status=row["status"],
            last_error=row["last_error"],
        )

    def get_document_by_hash(self, document_hash: str) -> DocumentRecord | None:
        self.sync_registry_from_collection()
        row = self._registry.execute(
            "SELECT * FROM documents WHERE document_hash = ?",
            (document_hash,),
        ).fetchone()
        return self._record_from_row(row) if row else None

    def get_document_by_source_path(
        self,
        source_path: str,
    ) -> DocumentRecord | None:
        self.sync_registry_from_collection()
        row = self._registry.execute(
            "SELECT * FROM documents WHERE source_path = ?",
            (source_path,),
        ).fetchone()
        return self._record_from_row(row) if row else None

    def get_document_by_id(self, document_id: str) -> DocumentRecord | None:
        self.sync_registry_from_collection()
        row = self._registry.execute(
            "SELECT * FROM documents WHERE document_id = ?",
            (document_id,),
        ).fetchone()
        return self._record_from_row(row) if row else None

    def list_documents(self) -> list[DocumentRecord]:
        self.sync_registry_from_collection()
        rows = self._registry.execute(
            "SELECT * FROM documents ORDER BY filename COLLATE NOCASE"
        ).fetchall()
        return [self._record_from_row(row) for row in rows]

    def upsert_document(self, record: DocumentRecord) -> None:
        self._registry.execute(
            """
            INSERT INTO documents (
                document_id, document_hash, filename, file_type,
                source_path, project, folder, file_size, chunk_count,
                modified_at, indexed_at, status, last_error
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(document_id) DO UPDATE SET
                document_hash = excluded.document_hash,
                filename = excluded.filename,
                file_type = excluded.file_type,
                source_path = excluded.source_path,
                project = excluded.project,
                folder = excluded.folder,
                file_size = excluded.file_size,
                chunk_count = excluded.chunk_count,
                modified_at = excluded.modified_at,
                indexed_at = excluded.indexed_at,
                status = excluded.status,
                last_error = excluded.last_error
            """,
            (
                record.document_id,
                record.document_hash,
                record.filename,
                record.file_type,
                record.source_path,
                record.project,
                record.folder,
                record.file_size,
                record.chunk_count,
                record.modified_at,
                record.indexed_at,
                record.status,
                record.last_error,
            ),
        )
        self._registry.commit()

    def mark_missing(self, document_id: str) -> None:
        self._registry.execute(
            "UPDATE documents SET status = 'missing' WHERE document_id = ?",
            (document_id,),
        )
        self._registry.commit()

    def mark_error(self, document_id: str, message: str) -> None:
        self._registry.execute(
            """
            UPDATE documents
            SET status = 'error', last_error = ?
            WHERE document_id = ?
            """,
            (message, document_id),
        )
        self._registry.commit()

    def add_chunks(
        self,
        ids: list[str],
        documents: list[str],
        metadatas: list[dict[str, Any]],
        embeddings: list[list[float]],
    ) -> None:
        try:
            self.collection.add(
                ids=ids,
                documents=documents,
                metadatas=metadatas,
                embeddings=embeddings,
            )
        except Exception as error:
            raise IndexError(f"Could not add document chunks: {error}") from error

    def delete_chunks_by_document_id(self, document_id: str) -> int:
        try:
            result = self.collection.get(
                where={"document_id": document_id},
                include=["metadatas"],
            )
            ids = result.get("ids", [])
            if ids:
                self.collection.delete(ids=ids)
            return len(ids)
        except Exception as error:
            raise IndexError(
                f"Could not delete chunks for document {document_id}: {error}"
            ) from error

    def delete_document(self, document_id: str) -> int:
        deleted = self.delete_chunks_by_document_id(document_id)
        self._registry.execute(
            "DELETE FROM documents WHERE document_id = ?",
            (document_id,),
        )
        self._registry.commit()
        return deleted

    def get_all_chunks(self) -> list[dict[str, Any]]:
        try:
            result = self.collection.get(
                include=["documents", "metadatas"],
            )
        except Exception as error:
            raise IndexError(
                f"Could not read indexed chunks: {error}"
            ) from error

        chunks = []
        for chunk_id, text, metadata in zip(
            result.get("ids", []),
            result.get("documents", []),
            result.get("metadatas", []),
        ):
            chunks.append({
                "id": chunk_id,
                "text": text,
                "metadata": metadata or {},
            })
        return chunks

    def semantic_query(
        self,
        embedding: list[float],
        n_results: int,
    ) -> dict[str, list[Any]]:
        try:
            return self.collection.query(
                query_embeddings=[embedding],
                n_results=max(1, n_results),
                include=["documents", "metadatas", "distances"],
            )
        except Exception as error:
            raise IndexError(
                f"Could not query the document collection: {error}"
            ) from error

    def count(self) -> int:
        try:
            return int(self.collection.count())
        except Exception as error:
            raise IndexError(
                f"Could not count indexed chunks: {error}"
            ) from error

    def close(self) -> None:
        self._registry.close()
