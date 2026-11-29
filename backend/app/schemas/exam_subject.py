"""Exam-subject mapping schemas."""
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class SubjectRef(BaseModel):
    """Lightweight subject reference embedded in exam-subject responses."""

    id: UUID
    code: str
    name: str

    model_config = ConfigDict(from_attributes=True)


class ExamSubjectCreate(BaseModel):
    exam_id: UUID
    subject_id: UUID
    weightage: Optional[float] = Field(default=None, ge=0)


class ExamSubjectUpdate(BaseModel):
    weightage: Optional[float] = Field(default=None, ge=0)


class ExamSubjectOut(BaseModel):
    id: UUID
    exam_id: UUID
    subject_id: UUID
    weightage: Optional[float] = None
    created_at: datetime
    subject: Optional[SubjectRef] = None

    model_config = ConfigDict(from_attributes=True)
