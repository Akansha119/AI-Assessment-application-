"""AI integration schemas: generation jobs, tutor chat and citations."""
from datetime import datetime
from typing import List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.question import Difficulty, QuestionOut


class GeneratedQuestionOption(BaseModel):
    option_id: str = Field(min_length=1, max_length=10)
    option_text: str = Field(min_length=1)
    is_correct: bool = False


class GeneratedQuestion(BaseModel):
    question_text: str = Field(min_length=5)
    explanation: Optional[str] = None
    difficulty: Difficulty = "medium"
    options: List[GeneratedQuestionOption] = Field(min_length=2, max_length=6)


class GeneratedQuestionBatch(BaseModel):
    questions: List[GeneratedQuestion] = Field(default_factory=list)


class QuestionGenerationRequest(BaseModel):
    exam_id: UUID
    subject_id: UUID
    topic_id: Optional[UUID] = None
    count: int = Field(default=5, ge=1, le=20)
    difficulty: Difficulty = "medium"
    instructions: Optional[str] = Field(default=None, max_length=2000)
    source_ids: Optional[List[UUID]] = None


class QuestionGenerationJobOut(BaseModel):
    id: UUID
    exam_id: UUID
    subject_id: UUID
    topic_id: Optional[UUID]
    status: str
    provider: str
    model: str
    difficulty: str
    count_requested: int
    count_generated: int
    instructions: Optional[str]
    source_ids: List[UUID] = Field(default_factory=list)
    question_ids: List[UUID] = Field(default_factory=list)
    error: Optional[str]
    created_at: datetime
    completed_at: Optional[datetime]
    questions: List[QuestionOut] = Field(default_factory=list)


class Citation(BaseModel):
    source_id: UUID
    source_title: str
    chunk_id: UUID
    excerpt: str


class AIChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    conversation_id: Optional[UUID] = None


class AIChatResponse(BaseModel):
    conversation_id: UUID
    reply: str
    citations: List[Citation] = Field(default_factory=list)
    provider: str
    model: str


class ConversationOut(BaseModel):
    id: UUID
    title: str
    created_at: datetime
    last_message_at: Optional[datetime]

    model_config = ConfigDict(from_attributes=True)


class MessageOut(BaseModel):
    id: UUID
    role: Literal["user", "assistant", "system"]
    content: str
    citations: List[Citation] = Field(default_factory=list)
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ConversationDetailOut(ConversationOut):
    messages: List[MessageOut] = Field(default_factory=list)


class AIUsageOut(BaseModel):
    generation_jobs: int = 0
    jobs_completed: int = 0
    jobs_failed: int = 0
    drafts_generated: int = 0
    conversations: int = 0
    messages: int = 0
