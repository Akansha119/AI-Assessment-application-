"""Question bank schemas (public vs admin views, versioning, reviews)."""
from datetime import datetime
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

QuestionType = Literal["mcq_single", "mcq_multi", "true_false"]
Difficulty = Literal["easy", "medium", "hard"]
Category = Literal["historical", "ai_generated"]
QuestionStatus = Literal[
    "draft", "pending", "approved", "published", "rejected", "changes_requested"
]
ReviewDecision = Literal["approved", "rejected", "changes_requested"]


class QuestionOptionIn(BaseModel):
    option_id: str = Field(min_length=1, max_length=10)
    option_text: str = Field(min_length=1)
    is_correct: bool = False
    display_order: Optional[int] = None


class QuestionOptionOut(BaseModel):
    option_id: str
    option_text: str
    is_correct: bool
    display_order: int

    model_config = ConfigDict(from_attributes=True)


class QuestionOptionPublic(BaseModel):
    option_id: str
    option_text: str

    model_config = ConfigDict(from_attributes=True)


class QuestionSourceIn(BaseModel):
    source_id: UUID
    source_chunk_id: Optional[UUID] = None
    page_section: Optional[str] = Field(default=None, max_length=100)
    excerpt: Optional[str] = None


class QuestionSourceOut(BaseModel):
    id: UUID
    source_id: UUID
    source_chunk_id: Optional[UUID]
    page_section: Optional[str]
    excerpt: Optional[str]
    retrieval_timestamp: Optional[datetime]

    model_config = ConfigDict(from_attributes=True)


class QuestionContent(BaseModel):
    question_text: str = Field(min_length=5)
    explanation: Optional[str] = None
    difficulty: Difficulty = "medium"
    correct_answer: Optional[str] = None
    options: list[QuestionOptionIn] = Field(default_factory=list)
    sources: list[QuestionSourceIn] = Field(default_factory=list)

    @model_validator(mode="after")
    def _check_options(self):
        return self


class QuestionCreate(QuestionContent):
    exam_id: UUID
    subject_id: UUID
    topic_id: Optional[UUID] = None
    category: Category = "historical"
    question_type: QuestionType = "mcq_single"


class QuestionVersionCreate(QuestionContent):
    submit_for_review: bool = False


class QuestionUpdate(BaseModel):
    question_text: Optional[str] = Field(default=None, min_length=5)
    explanation: Optional[str] = None
    difficulty: Optional[Difficulty] = None
    correct_answer: Optional[str] = None
    options: Optional[list[QuestionOptionIn]] = None
    sources: Optional[list[QuestionSourceIn]] = None


class QuestionVersionOut(BaseModel):
    id: UUID
    question_id: UUID
    version_number: int
    question_text: str
    correct_answer: Optional[str]
    explanation: Optional[str]
    difficulty: str
    approval_status: str
    reviewer_id: Optional[UUID]
    approved_at: Optional[datetime]
    published_at: Optional[datetime]
    is_current: bool
    created_at: datetime
    options: list[QuestionOptionOut] = Field(default_factory=list)
    sources: list[QuestionSourceOut] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class QuestionOut(BaseModel):
    id: UUID
    exam_id: UUID
    subject_id: UUID
    topic_id: Optional[UUID]
    category: str
    question_type: str
    status: str
    current_version_id: Optional[UUID]
    is_active: bool
    created_at: datetime
    current_version: Optional[QuestionVersionOut] = None

    model_config = ConfigDict(from_attributes=True)


class QuestionPublicOut(BaseModel):
    id: UUID
    exam_id: UUID
    subject_id: UUID
    topic_id: Optional[UUID]
    question_type: str
    difficulty: str
    question_text: str
    version_number: int
    options: list[QuestionOptionPublic] = Field(default_factory=list)


class QuestionSourceCreate(BaseModel):
    source_id: UUID
    source_chunk_id: Optional[UUID] = None
    page_section: Optional[str] = Field(default=None, max_length=100)
    excerpt: Optional[str] = None


class ReviewOut(BaseModel):
    id: UUID
    version_id: UUID
    reviewer_id: Optional[UUID]
    decision: str
    notes: Optional[str]
    reviewed_at: Optional[datetime]
    created_at: datetime
    question_id: Optional[UUID] = None
    exam_id: Optional[UUID] = None
    question_text: Optional[str] = None
    version_number: Optional[int] = None
    version: Optional["QuestionVersionOut"] = None

    model_config = ConfigDict(from_attributes=True)


class ReviewDecisionIn(BaseModel):
    decision: ReviewDecision
    notes: Optional[str] = None
    publish: bool = True


class DuplicateCheckIn(BaseModel):
    question_text: Optional[str] = None
    threshold: float = Field(default=0.6, ge=0.0, le=1.0)
    limit: int = Field(default=5, ge=1, le=25)


class DuplicateMatch(BaseModel):
    question_id: UUID
    version_id: UUID
    question_text: str
    status: str
    score: float
    method: str
    exact: bool
    normalized: bool


class DuplicateCheckOut(BaseModel):
    checked_text_hash: str
    normalized_hash: str
    matches: list[DuplicateMatch]
