"""Exam pattern schemas."""
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ExamPatternBase(BaseModel):
    exam_id: UUID
    name: str = Field(min_length=1, max_length=100)
    total_questions: Optional[int] = Field(default=None, ge=0)
    marks_per_correct: Optional[float] = Field(default=None, ge=0)
    negative_marking_penalty: Optional[float] = Field(default=None, ge=0)
    duration_minutes: Optional[int] = Field(default=None, gt=0)
    difficulty_distribution: Optional[str] = None
    is_default: bool = False


class ExamPatternCreate(ExamPatternBase):
    pass


class ExamPatternUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    total_questions: Optional[int] = Field(default=None, ge=0)
    marks_per_correct: Optional[float] = Field(default=None, ge=0)
    negative_marking_penalty: Optional[float] = Field(default=None, ge=0)
    duration_minutes: Optional[int] = Field(default=None, gt=0)
    difficulty_distribution: Optional[str] = None
    is_default: Optional[bool] = None


class ExamPatternOut(ExamPatternBase):
    id: UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
