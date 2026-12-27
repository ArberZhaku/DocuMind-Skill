"""Document extraction, chunking, and indexing."""

from __future__ import annotations

import csv
import hashlib
import io
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Iterable

from docx import Document
from openpyxl import load_workbook
from pptx import Presentation
from pypdf import PdfReader

from .errors import IngestionError
from .ollama import OllamaClient
from .storage import DocumentRecord, DocuMindStore


SUPPORTED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".txt",
    ".md",
    ".xlsx",
    ".csv",
    ".pptx",
}


@dataclass
class ExtractedPage:
    location: str
    location_type: str
    text: str
    page_index: int


@dataclass
class IngestionResult:
    processed: int = 0
    skipped: int = 0
    failed: int = 0
    missing: int = 0
    pruned: int = 0


def validate_file(
    path: Path,
    max_file_size_mb: int,
    allow_symlinks: bool = False,
) -> Path:
    """Validate and resolve a source file."""

    path = path.expanduser()
    if path.is_symlink() and not allow_symlinks:
        raise IngestionError(
            f"Symlinks are disabled for safe file handling: {path}"
        )
    if not path.exists():
        raise IngestionError(f"Path does not exist: {path}")
    if not path.is_file():
        raise IngestionError(f"Expected a file: {path}")
    if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise IngestionError(
            f"Unsupported file type '{path.suffix}' for: {path.name}"
        )

    size = path.stat().st_size
    limit = max_file_size_mb * 1024 * 1024
    if size > limit:
        raise IngestionError(
            f"File exceeds the {max_file_size_mb} MB limit: {path.name}"
        )
    if size == 0:
        raise IngestionError(f"File is empty: {path.name}")
    return path.resolve()


def collect_files(
    input_path: Path,
    recursive: bool = True,
    allow_symlinks: bool = False,
    max_file_size_mb: int = 20,
) -> list[Path]:
    """Collect supported files from a file or directory."""

    input_path = input_path.expanduser()
    if input_path.is_symlink() and not allow_symlinks:
        raise IngestionError(
            f"Symlinks are disabled for safe file handling: {input_path}"
        )
    if not input_path.exists():
        raise IngestionError(f"Path does not exist: {input_path}")

    if input_path.is_file():
        return [validate_file(input_path, max_file_size_mb, allow_symlinks)]

    if not input_path.is_dir():
        raise IngestionError(f"Unsupported input path: {input_path}")

    root = input_path.resolve()
    iterator: Iterable[Path]
    iterator = root.rglob("*") if recursive else root.iterdir()
    files = []
    for path in iterator:
        if not path.is_file():
            continue
        if path.is_symlink() and not allow_symlinks:
            continue
        if path.suffix.lower() in SUPPORTED_EXTENSIONS:
            files.append(path.resolve())
    return sorted(files, key=lambda item: str(item).lower())


def get_file_hash(path: Path) -> str:
    """Return a SHA-256 content fingerprint."""

    hasher = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            hasher.update(block)
    return hasher.hexdigest()


def extract_pdf(path: Path) -> list[ExtractedPage]:
    """Extract text from PDF pages without OCR."""

    reader = PdfReader(str(path))
    if reader.is_encrypted:
        raise IngestionError(f"Encrypted PDF is not supported: {path.name}")

    pages = []
    for page_index, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        if text.strip():
            pages.append(
                ExtractedPage(
                    location=str(page_index),
                    location_type="page",
                    text=text,
                    page_index=page_index,
                )
            )
    return pages


def extract_docx(path: Path) -> list[ExtractedPage]:
    """Extract paragraphs and tables from a DOCX file."""

    document = Document(str(path))
    content = []
    for paragraph in document.paragraphs:
        if paragraph.text.strip():
            content.append(paragraph.text.strip())
    for table in document.tables:
        for row in table.rows:
            content.append(" | ".join(cell.text.strip() for cell in row.cells))
    text = "\n".join(content)
    if not text.strip():
        return []
    return [
        ExtractedPage(
            location="1",
            location_type="page",
            text=text,
            page_index=1,
        )
    ]


def extract_text_file(path: Path) -> list[ExtractedPage]:
    """Read UTF-8 or Windows-1252 text."""

    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        text = path.read_text(encoding="cp1252")
    if not text.strip():
        return []
    return [
        ExtractedPage(
            location="1",
            location_type="page",
            text=text,
            page_index=1,
        )
    ]


def extract_xlsx(path: Path) -> list[ExtractedPage]:
    """Extract worksheet rows."""

    workbook = load_workbook(
        filename=str(path),
        read_only=True,
        data_only=True,
    )
    pages = []
    try:
        for sheet_index, sheet in enumerate(workbook.worksheets, start=1):
            rows = []
            for row in sheet.iter_rows(values_only=True):
                values = [
                    str(value) if value is not None else ""
                    for value in row
                ]
                if any(value.strip() for value in values):
                    rows.append(" | ".join(values))
            if rows:
                text = f"Worksheet: {sheet.title}\n" + "\n".join(rows)
                pages.append(
                    ExtractedPage(
                        location=sheet.title,
                        location_type="worksheet",
                        text=text,
                        page_index=sheet_index,
                    )
                )
    finally:
        workbook.close()
    return pages


def extract_csv(path: Path) -> list[ExtractedPage]:
    """Extract CSV rows with dialect detection."""

    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        text = path.read_text(encoding="cp1252")

    sample = text[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample)
    except csv.Error:
        dialect = csv.excel

    rows = []
    for row in csv.reader(io.StringIO(text, newline=""), dialect):
        if any(cell.strip() for cell in row):
            rows.append(" | ".join(row))
    content = "\n".join(rows)
    if not content.strip():
        return []
    return [
        ExtractedPage(
            location="1",
            location_type="page",
            text=content,
            page_index=1,
        )
    ]


def extract_pptx(path: Path) -> list[ExtractedPage]:
    """Extract slide text and tables."""

    presentation = Presentation(str(path))
    pages = []
    for slide_index, slide in enumerate(presentation.slides, start=1):
        content = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                text = shape.text.strip()
                if text:
                    content.append(text)
            if shape.has_table:
                for row in shape.table.rows:
                    content.append(
                        " | ".join(cell.text.strip() for cell in row.cells)
                    )
        text = "\n".join(content)
        if text.strip():
            pages.append(
                ExtractedPage(
                    location=str(slide_index),
                    location_type="slide",
                    text=text,
                    page_index=slide_index,
                )
            )
    return pages


def extract_document(path: Path) -> list[ExtractedPage]:
    """Extract text from a supported source document."""

    extension = path.suffix.lower()
    extractors = {
        ".pdf": extract_pdf,
        ".docx": extract_docx,
        ".txt": extract_text_file,
        ".md": extract_text_file,
        ".xlsx": extract_xlsx,
        ".csv": extract_csv,
        ".pptx": extract_pptx,
    }
    extractor = extractors.get(extension)
    if extractor is None:
        raise IngestionError(f"Unsupported file type: {extension}")

    try:
        return extractor(path)
    except IngestionError:
        raise
    except Exception as error:
        raise IngestionError(
            f"Could not extract text from {path.name}: {error}"
        ) from error


def chunk_text(
    text: str,
    chunk_size: int,
    overlap: int,
) -> list[str]:
    """Split text at whitespace boundaries with overlap."""

    normalized = re.sub(r"\s+", " ", text).strip()
    if not normalized:
        return []
    if chunk_size <= 0 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("Invalid chunk size or overlap.")

    chunks = []
    start = 0
    while start < len(normalized):
        end = min(start + chunk_size, len(normalized))
        if end < len(normalized):
            boundary = normalized.rfind(" ", start, end)
            if boundary > start:
                end = boundary
        chunk = normalized[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(normalized):
            break
        start = max(end - overlap, start + 1)
    return chunks


def _iso_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _derive_project_folder(
    input_root: Path,
    file_path: Path,
    project: str | None,
) -> tuple[str, str]:
    if input_root.is_dir():
        project_name = project or input_root.name
        relative = file_path.parent.relative_to(input_root)
        folder = relative.as_posix() if relative.parts else "."
    else:
        project_name = project or file_path.parent.name
        folder = "."
    return project_name, folder


def _make_document_id(
    document_hash: str,
    store: DocuMindStore,
) -> str:
    candidates = [
        document_hash[:16],
        document_hash[:32],
        document_hash,
    ]
    for candidate in candidates:
        record = store.get_document_by_id(candidate)
        if record is None or record.document_hash == document_hash:
            return candidate
    raise IngestionError("Could not allocate a unique document ID.")


class IngestionEngine:
    """Coordinate extraction, embeddings, and local indexing."""

    def __init__(
        self,
        store: DocuMindStore,
        ollama: OllamaClient,
        embedding_model: str,
        chunk_size: int,
        chunk_overlap: int,
        max_file_size_mb: int,
        recursive: bool,
        auto_reindex: bool,
        allow_symlinks: bool,
        progress: Callable[[str], None] | None = None,
    ) -> None:
        self.store = store
        self.ollama = ollama
        self.embedding_model = embedding_model
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.max_file_size_mb = max_file_size_mb
        self.recursive = recursive
        self.auto_reindex = auto_reindex
        self.allow_symlinks = allow_symlinks

        def silent_progress(message: str) -> None:
            del message
            return None

        self.progress = progress or silent_progress

    def _index_file(
        self,
        file_path: Path,
        input_root: Path,
        document_hash: str,
        project: str | None,
        old_record: DocumentRecord | None,
    ) -> DocumentRecord:
        pages = extract_document(file_path)
        if not pages:
            raise IngestionError(
                f"No extractable text found in {file_path.name}"
            )

        document_id = _make_document_id(document_hash, self.store)
        chunks = []
        page_metadata = []

        for page in pages:
            page_chunks = chunk_text(
                page.text,
                self.chunk_size,
                self.chunk_overlap,
            )
            for chunk_index, chunk in enumerate(page_chunks):
                chunks.append(chunk)
                page_metadata.append((page, chunk_index))

        if not chunks:
            raise IngestionError(
                f"No text chunks could be created from {file_path.name}"
            )

        project_name, folder = _derive_project_folder(
            input_root,
            file_path,
            project,
        )
        indexed_at = _iso_now()
        modified_at = datetime.fromtimestamp(
            file_path.stat().st_mtime,
            timezone.utc,
        ).isoformat()
        file_size = file_path.stat().st_size

        ids = []
        metadatas = []
        embeddings = []
        for chunk_index, (chunk, (page, page_chunk_index)) in enumerate(
            zip(chunks, page_metadata)
        ):
            ids.append(
                f"{document_id}_{page.page_index}_{page_chunk_index}"
            )
            metadatas.append({
                "document_id": document_id,
                "document_hash": document_hash,
                "filename": file_path.name,
                "file_type": file_path.suffix.lower(),
                "page": page.location,
                "location_type": page.location_type,
                "page_index": page.page_index,
                "chunk_index": chunk_index,
                "source_path": str(file_path),
                "project": project_name,
                "folder": folder,
                "file_size": file_size,
                "modified_at": modified_at,
                "indexed_at": indexed_at,
                "chunk_count": len(chunks),
            })
            embeddings.append(
                self.ollama.embed(chunk, self.embedding_model)
            )

        try:
            self.store.add_chunks(
                ids=ids,
                documents=chunks,
                metadatas=metadatas,
                embeddings=embeddings,
            )
            record = DocumentRecord(
                document_id=document_id,
                document_hash=document_hash,
                filename=file_path.name,
                file_type=file_path.suffix.lower(),
                source_path=str(file_path),
                project=project_name,
                folder=folder,
                file_size=file_size,
                chunk_count=len(chunks),
                modified_at=modified_at,
                indexed_at=indexed_at,
                status="indexed",
            )
            self.store.upsert_document(record)
        except Exception as error:
            try:
                self.store.delete_chunks_by_document_id(document_id)
            except Exception as cleanup_error:
                self.progress(
                    f"Cleanup failed after indexing error: {cleanup_error}"
                )
            raise IngestionError(
                f"Could not index {file_path.name}: {error}"
            ) from error

        if old_record is not None and old_record.document_id != document_id:
            self.store.delete_document(old_record.document_id)
        return record

    def _update_moved_record(
        self,
        record: DocumentRecord,
        file_path: Path,
        input_root: Path,
        project: str | None,
    ) -> DocumentRecord:
        project_name, folder = _derive_project_folder(
            input_root,
            file_path,
            project,
        )
        updated = DocumentRecord(
            document_id=record.document_id,
            document_hash=record.document_hash,
            filename=file_path.name,
            file_type=file_path.suffix.lower(),
            source_path=str(file_path),
            project=project_name,
            folder=folder,
            file_size=file_path.stat().st_size,
            chunk_count=record.chunk_count,
            modified_at=datetime.fromtimestamp(
                file_path.stat().st_mtime,
                timezone.utc,
            ).isoformat(),
            indexed_at=record.indexed_at,
            status="indexed",
        )
        self.store.upsert_document(updated)
        return updated

    def ingest_paths(
        self,
        input_paths: list[Path],
        project: str | None = None,
        prune_missing: bool = False,
    ) -> IngestionResult:
        """Ingest files and synchronize modified/moved source paths."""

        result = IngestionResult()
        files_with_roots: list[tuple[Path, Path]] = []

        for input_path in input_paths:
            root = input_path.expanduser()
            if not root.is_absolute():
                root = (Path.cwd() / root).absolute()
            try:
                files = collect_files(
                    root,
                    recursive=self.recursive,
                    allow_symlinks=self.allow_symlinks,
                    max_file_size_mb=self.max_file_size_mb,
                )
            except IngestionError as error:
                self.progress(f"ERROR: {error}")
                result.failed += 1
                continue
            for file_path in files:
                files_with_roots.append((file_path, root.resolve()))

        if not files_with_roots:
            self.progress("No supported documents found.")
            return result

        self.store.sync_registry_from_collection()
        for file_path, input_root in files_with_roots:
            try:
                validate_file(
                    file_path,
                    self.max_file_size_mb,
                    self.allow_symlinks,
                )
                document_hash = get_file_hash(file_path)
                by_path = self.store.get_document_by_source_path(
                    str(file_path)
                )
                by_hash = self.store.get_document_by_hash(document_hash)

                if by_hash is not None:
                    updated = self._update_moved_record(
                        by_hash,
                        file_path,
                        input_root,
                        project,
                    )
                    if by_path is not None and by_path.document_id != updated.document_id:
                        self.store.delete_document(by_path.document_id)
                    self.progress(
                        f"SKIPPED: {file_path.name} (already indexed)"
                    )
                    result.skipped += 1
                    continue

                if by_path is not None:
                    if not self.auto_reindex:
                        self.progress(
                            f"SKIPPED: {file_path.name} (re-indexing disabled)"
                        )
                        result.skipped += 1
                        continue
                    self.progress(f"RE-INDEXING: {file_path.name}")
                    self._index_file(
                        file_path,
                        input_root,
                        document_hash,
                        project,
                        by_path,
                    )
                    result.processed += 1
                    continue

                self.progress(f"PROCESSING: {file_path.name}")
                self._index_file(
                    file_path,
                    input_root,
                    document_hash,
                    project,
                    None,
                )
                result.processed += 1
            except Exception as error:
                self.progress(f"ERROR: {file_path.name}: {error}")
                result.failed += 1

        missing, pruned = self.sync_missing(input_paths, prune_missing)
        result.missing += missing
        result.pruned += pruned
        return result

    def sync_missing(
        self,
        input_paths: list[Path],
        prune: bool,
    ) -> tuple[int, int]:
        """Mark or prune registry records whose source files disappeared."""

        roots = [path.expanduser().resolve() for path in input_paths]
        missing = 0
        pruned = 0

        for record in self.store.list_documents():
            if record.source_path is None:
                continue
            source = Path(record.source_path)
            under_root = any(
                source == root
                or source.is_relative_to(root)
                for root in roots
            )
            if not under_root or source.exists():
                continue

            missing += 1
            if prune:
                self.store.delete_document(record.document_id)
                pruned += 1
            else:
                self.store.mark_missing(record.document_id)
        return missing, pruned
