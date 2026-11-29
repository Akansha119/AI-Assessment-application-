"""Syllabus version schemas."""
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class SyllabusVersionCreate(BaseModel):
    exam_id: UUID
    version: str = Field(min_length=1, max_length=50)
    title: str = Field(min_length=1, max_length=255)
    description: Optional[str] = None
    effective_from: Optional[str] = Field(default=None, max_length=50)
    is_active: bool = True


class SyllabusVersionUpdate(BaseModel):
    version: Optional[str] = Field(default=None, min_length=1, max_length=50)
    title: Optional[str] = Field(default=None, min_length=1, max_length=255)
    description: Optional[str] = None
    effective_from: Optional[str] = Field(default=None, max_length=50)
    is_active: Optional[bool] = None


class SyllabusVersionOut(BaseModel):
    id: UUID
    exam_id: UUID
    version: str
    title: str
    description: Optional[str] = None
    effective_from: Optional[str] = None
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
