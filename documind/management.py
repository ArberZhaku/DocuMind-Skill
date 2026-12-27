"""Document listing, deletion, and synchronization."""

from __future__ import annotations

from pathlib import Path

from .errors import IndexError
from .ingestion import IngestionEngine, IngestionResult
from .storage import DocumentRecord, DocuMindStore


class DocumentManager:
    """Manage documents already present in the local index."""

    def __init__(
        self,
        store: DocuMindStore,
        ingestion: IngestionEngine,
    ) -> None:
        self.store = store
        self.ingestion = ingestion

    def list_documents(self) -> list[DocumentRecord]:
        return self.store.list_documents()

    def delete(self, selector: str) -> tuple[DocumentRecord, int]:
        """Delete by exact document ID or unique filename."""

        record = self.store.get_document_by_id(selector)
        if record is None:
            matches = [
                item
                for item in self.store.list_documents()
                if item.filename.casefold() == selector.casefold()
            ]
            if len(matches) == 0:
                raise IndexError(
                    f"No indexed document matches '{selector}'."
                )
            if len(matches) > 1:
                raise IndexError(
                    f"Filename '{selector}' is ambiguous. "
                    "Use its document ID from --list."
                )
            record = matches[0]

        deleted_chunks = self.store.delete_document(record.document_id)
        return record, deleted_chunks

    def sync_all(self, prune_missing: bool = False) -> IngestionResult:
        """Re-index modified files and handle missing source files."""

        result = IngestionResult()
        for record in self.store.list_documents():
            if record.source_path is None:
                self.store.mark_missing(record.document_id)
                result.missing += 1
                continue

            source = Path(record.source_path)
            if not source.exists():
                if prune_missing:
                    self.store.delete_document(record.document_id)
                    result.pruned += 1
                else:
                    self.store.mark_missing(record.document_id)
                result.missing += 1
                continue

            file_result = self.ingestion.ingest_paths(
                [source],
                project=record.project,
                prune_missing=False,
            )
            result.processed += file_result.processed
            result.skipped += file_result.skipped
            result.failed += file_result.failed
            result.missing += file_result.missing
            result.pruned += file_result.pruned

        return result
