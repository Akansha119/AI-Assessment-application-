"""Source repository service: metadata, versions, uploads, chunks.

Raises:
    LookupError — source/version not found.
    ValueError  — duplicate title/checksum or unreadable upload.
"""
import hashlib
from pathlib import Path
from typing import List, Optional
from uuid import uuid4

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.models.source import Source, SourceChunk, SourceDocument, SourceVersion
from app.repositories.source_repository import (
    SourceChunkRepository,
    SourceDocumentRepository,
    SourceRepository,
    SourceVersionRepository,
)
from app.schemas.source import SourceCreate, SourceUpdate
from app.services.embedding_service import embedding_service

STORAGE_ROOT = Path(__file__).resolve().parents[2] / "storage"
CHUNK_SIZE = 1200
TEXT_SUFFIXES = {".txt", ".md", ".markdown", ".csv", ".json", ".html", ".htm"}
TEXT_MIMES = {
    "text/plain",
    "text/markdown",
    "text/csv",
    "application/json",
    "text/html",
}


def chunk_text(text: str, size: int = CHUNK_SIZE) -> List[str]:
    paragraphs = [p.strip() for p in text.replace("\r\n", "\n").split("\n\n")]
    chunks: List[str] = []
    buffer = ""
    for paragraph in paragraphs:
        if not paragraph:
            continue
        candidate = f"{buffer}\n\n{paragraph}".strip() if buffer else paragraph
        if len(candidate) <= size:
            buffer = candidate
            continue
        if buffer:
            chunks.append(buffer)
        while len(paragraph) > size:
            chunks.append(paragraph[:size])
            paragraph = paragraph[size:]
        buffer = paragraph
    if buffer:
        chunks.append(buffer)
    return chunks


class SourceService:
    def __init__(self, db: Session):
        self.db = db
        self.sources = SourceRepository(db)
        self.versions = SourceVersionRepository(db)
        self.documents = SourceDocumentRepository(db)
        self.chunks = SourceChunkRepository(db)

    def create(self, source_in: SourceCreate) -> Source:
        if self.sources.get_by_title(source_in.title):
            raise ValueError("A source with this title already exists")
        source = Source(**source_in.model_dump())
        self.db.add(source)
        self.db.commit()
        self.db.refresh(source)
        return source

    def update(self, source_id, source_in: SourceUpdate) -> Source:
        source = self.sources.get(source_id)
        if source is None:
            raise LookupError("Source not found")
        data = source_in.model_dump(exclude_unset=True)
        if "title" in data:
            existing = self.sources.get_by_title(data["title"])
            if existing and existing.id != source.id:
                raise ValueError("A source with this title already exists")
        for field, value in data.items():
            setattr(source, field, value)
        self.db.add(source)
        self.db.commit()
        self.db.refresh(source)
        return source

    def retire(self, source_id) -> bool:
        return self.sources.soft_delete(source_id)

    def list_sources(self, skip: int = 0, limit: int = 100):
        return self.sources.list_sources(skip=skip, limit=limit)

    def count_sources(self) -> int:
        return self.sources.count_sources()

    def add_version(self, source_id, version_label: str, notes: Optional[str] = None):
        if self.sources.get(source_id) is None:
            raise LookupError("Source not found")
        version = SourceVersion(
            source_id=source_id, version_label=version_label, notes=notes
        )
        self.db.add(version)
        self.db.commit()
        self.db.refresh(version)
        return version

    def list_versions(self, source_id, skip: int = 0, limit: int = 100):
        if self.sources.get(source_id) is None:
            raise LookupError("Source not found")
        return self.versions.get_by_source(source_id, skip=skip, limit=limit)

    def count_versions(self, source_id) -> int:
        return self.versions.count_by_source(source_id)

    def _extract_text(self, filename: str, mime: str, raw: bytes) -> Optional[str]:
        suffix = Path(filename).suffix.lower()
        if mime in TEXT_MIMES or suffix in TEXT_SUFFIXES:
            try:
                return raw.decode("utf-8")
            except UnicodeDecodeError:
                return raw.decode("utf-8", errors="ignore")
        return None

    def upload_document(
        self,
        source_id,
        upload: UploadFile,
        version_label: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> SourceDocument:
        source = self.sources.get(source_id)
        if source is None:
            raise LookupError("Source not found")
        raw = upload.file.read()
        if not raw:
            raise ValueError("Uploaded document is empty")
        checksum = hashlib.sha256(raw).hexdigest()
        if self.documents.get_by_checksum(checksum):
            raise ValueError("This document has already been uploaded")

        version = SourceVersion(
            source_id=source.id,
            version_label=version_label or f"auto-{checksum[:8]}",
            checksum=checksum,
            notes=notes,
        )
        self.db.add(version)
        self.db.commit()
        self.db.refresh(version)

        filename = Path(upload.filename or "upload.bin").name
        directory = STORAGE_ROOT / "sources" / str(source.id)
        directory.mkdir(parents=True, exist_ok=True)
        storage_path = directory / f"{uuid4().hex}-{filename}"
        storage_path.write_bytes(raw)

        text = self._extract_text(filename, upload.content_type or "", raw)
        document = SourceDocument(
            source_version_id=version.id,
            filename=filename,
            mime_type=upload.content_type or "application/octet-stream",
            size_bytes=len(raw),
            checksum=checksum,
            storage_path=str(storage_path),
            extracted_text=text,
        )
        self.db.add(document)
        self.db.commit()
        self.db.refresh(document)

        if text:
            for index, chunk in enumerate(chunk_text(text)):
                self.db.add(
                    SourceChunk(
                        source_document_id=document.id,
                        source_id=source.id,
                        chunk_index=index,
                        content=chunk,
                        token_count=len(chunk.split()),
                        embedding=embedding_service.to_json(
                            embedding_service.embed(chunk)
                        ),
                    )
                )
            self.db.commit()
        return document

    def list_chunks(self, source_id, skip: int = 0, limit: int = 100):
        if self.sources.get(source_id) is None:
            raise LookupError("Source not found")
        return self.chunks.list_by_source(source_id, skip=skip, limit=limit)

    def count_chunks(self, source_id) -> int:
        return self.chunks.count_by_source(source_id)
