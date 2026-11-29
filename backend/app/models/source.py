"""Source repository models (sources, versions, documents, chunks)."""
import uuid
from typing import List, Optional

from sqlalchemy import Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, BaseModel


class Source(Base, BaseModel):
    __tablename__ = "sources"

    title: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    source_type: Mapped[str] = mapped_column(
        String(50), nullable=False, default="book"
    )
    publisher: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    url: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    publication_date: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    edition: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    license: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    version_label: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_disputed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    versions: Mapped[List["SourceVersion"]] = relationship(
        "SourceVersion", back_populates="source", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Source id={self.id} title={self.title!r}>"


class SourceVersion(Base, BaseModel):
    __tablename__ = "source_versions"

    source_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("sources.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version_label: Mapped[str] = mapped_column(String(100), nullable=False)
    checksum: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    source = relationship("Source", back_populates="versions")
    documents: Mapped[List["SourceDocument"]] = relationship(
        "SourceDocument", back_populates="version", cascade="all, delete-orphan"
    )


class SourceDocument(Base, BaseModel):
    __tablename__ = "source_documents"

    source_version_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("source_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    filename: Mapped[str] = mapped_column(String(500), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    checksum: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    storage_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    extracted_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    version = relationship("SourceVersion", back_populates="documents")
    chunks: Mapped[List["SourceChunk"]] = relationship(
        "SourceChunk", back_populates="document", cascade="all, delete-orphan"
    )


class SourceChunk(Base, BaseModel):
    __tablename__ = "source_chunks"

    source_document_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("source_documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("sources.id", ondelete="CASCADE"), nullable=False, index=True
    )
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    page_section: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    token_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    # JSON-encoded vector on SQLite; a pgvector column can replace this on Postgres.
    embedding: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    document = relationship("SourceDocument", back_populates="chunks")
