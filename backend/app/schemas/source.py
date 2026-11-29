"""Source repository schemas."""
from datetime import datetime
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

SourceType = Literal["book", "article", "website", "report", "pdf", "other"]


class SourceBase(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    source_type: SourceType = "book"
    publisher: Optional[str] = Field(default=None, max_length=255)
    url: Optional[str] = Field(default=None, max_length=1000)
    publication_date: Optional[str] = Field(default=None, max_length=20)
    edition: Optional[str] = Field(default=None, max_length=100)
    license: Optional[str] = Field(default=None, max_length=255)
    version_label: Optional[str] = Field(default=None, max_length=100)
    description: Optional[str] = None
    is_active: bool = True
    is_disputed: bool = False


class SourceCreate(SourceBase):
    pass


class SourceUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=500)
    source_type: Optional[SourceType] = None
    publisher: Optional[str] = Field(default=None, max_length=255)
    url: Optional[str] = Field(default=None, max_length=1000)
    publication_date: Optional[str] = Field(default=None, max_length=20)
    edition: Optional[str] = Field(default=None, max_length=100)
    license: Optional[str] = Field(default=None, max_length=255)
    version_label: Optional[str] = Field(default=None, max_length=100)
    description: Optional[str] = None
    is_active: Optional[bool] = None
    is_disputed: Optional[bool] = None


class SourceOut(SourceBase):
    id: UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SourceVersionCreate(BaseModel):
    version_label: str = Field(min_length=1, max_length=100)
    notes: Optional[str] = None


class SourceVersionOut(BaseModel):
    id: UUID
    source_id: UUID
    version_label: str
    checksum: Optional[str]
    notes: Optional[str]
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SourceDocumentOut(BaseModel):
    id: UUID
    source_version_id: UUID
    filename: str
    mime_type: str
    size_bytes: int
    checksum: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SourceChunkOut(BaseModel):
    id: UUID
    source_document_id: UUID
    source_id: UUID
    chunk_index: int
    page_section: Optional[str]
    content: str
    token_count: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
