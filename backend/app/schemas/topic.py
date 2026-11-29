"""Topic schemas."""
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class TopicBase(BaseModel):
    subject_id: UUID
    parent_id: Optional[UUID] = None
    name: str = Field(min_length=1, max_length=255)
    description: Optional[str] = None


class TopicCreate(TopicBase):
    pass


class TopicUpdate(BaseModel):
    parent_id: Optional[UUID] = None
    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    description: Optional[str] = None


class TopicOut(TopicBase):
    id: UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
