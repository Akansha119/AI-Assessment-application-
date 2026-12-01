"""Assessment schemas: tests, attempts, answers, results and analytics."""
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

TEST_TYPES = (
    "topic_wise",
    "subject_wise",
    "full_length",
    "previous_year",
    "custom_practice",
    "ai_recommended",
)


class TestCreate(BaseModel):
    exam_id: UUID
    title: str = Field(min_length=3, max_length=200)
    description: Optional[str] = None
    test_type: str = "custom_practice"
    subject_id: Optional[UUID] = None
    topic_id: Optional[UUID] = None
    duration_minutes: int = Field(default=60, ge=1, le=600)
    marks_per_correct: float = Field(default=1.0, ge=0, le=100)
    negative_marks: float = Field(default=0.0, ge=0, le=100)
    randomize_questions: bool = False
    randomize_options: bool = False
    question_version_ids: Optional[List[UUID]] = None
    count: int = Field(default=10, ge=1, le=200)
    difficulty: Optional[str] = None

    @model_validator(mode="after")
    def _check_type(self):
        if self.test_type not in TEST_TYPES:
            raise ValueError(f"test_type must be one of {', '.join(TEST_TYPES)}")
        return self


class TestUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=3, max_length=200)
    description: Optional[str] = None
    test_type: Optional[str] = None
    subject_id: Optional[UUID] = None
    topic_id: Optional[UUID] = None
    duration_minutes: Optional[int] = Field(default=None, ge=1, le=600)
    marks_per_correct: Optional[float] = Field(default=None, ge=0, le=100)
    negative_marks: Optional[float] = Field(default=None, ge=0, le=100)
    randomize_questions: Optional[bool] = None
    randomize_options: Optional[bool] = None
    is_active: Optional[bool] = None


class TestQuestionStaffOut(BaseModel):
    question_version_id: UUID
    question_id: UUID
    display_order: int
    marks: float
    question_text: str
    question_type: str
    difficulty: str
    explanation: Optional[str] = None
    correct_answer: Optional[str] = None
    options: list[dict] = Field(default_factory=list)


class TestOut(BaseModel):
    id: UUID
    exam_id: UUID
    subject_id: Optional[UUID] = None
    topic_id: Optional[UUID] = None
    title: str
    description: Optional[str] = None
    test_type: str
    duration_minutes: int
    marks_per_correct: float
    negative_marks: float
    randomize_questions: bool
    randomize_options: bool
    status: str
    is_active: bool
    question_count: int
    total_marks: float
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TestDetailOut(TestOut):
    questions: List[TestQuestionStaffOut] = Field(default_factory=list)


class TestStudentQuestionOut(BaseModel):
    question_version_id: UUID
    display_order: int
    marks: float
    question_text: str
    question_type: str
    difficulty: str
    options: List[dict] = Field(default_factory=list)


class TestStudentDetailOut(TestOut):
    questions: List[TestStudentQuestionOut] = Field(default_factory=list)


class AttemptQuestionOut(BaseModel):
    question_version_id: UUID
    display_order: int
    marks: float
    question_text: str
    question_type: str
    difficulty: str
    options: List[dict] = Field(default_factory=list)
    selected_option_ids: List[str] = Field(default_factory=list)
    is_marked_for_review: bool = False
    time_spent_seconds: int = 0


class AttemptOut(BaseModel):
    id: UUID
    test_id: UUID
    test_title: str
    status: str
    started_at: datetime
    expires_at: datetime
    submitted_at: Optional[datetime] = None
    remaining_seconds: int
    time_limit_enforced: bool
    marks_per_correct: float
    negative_marks: float
    questions: List[AttemptQuestionOut] = Field(default_factory=list)
    result: Optional["ResultOut"] = None


class AnswerSaveIn(BaseModel):
    question_version_id: UUID
    selected_option_ids: List[str] = Field(default_factory=list)
    time_spent_seconds: int = Field(default=0, ge=0, le=3600)
    is_marked_for_review: Optional[bool] = None


class ReviewFlagIn(BaseModel):
    question_version_id: UUID
    is_marked_for_review: bool


class AnswerOut(BaseModel):
    question_version_id: UUID
    selected_option_ids: List[str]
    is_marked_for_review: bool
    answered_at: Optional[datetime]
    time_spent_seconds: int


class ResultOut(BaseModel):
    id: UUID
    attempt_id: UUID
    test_id: UUID
    test_title: str
    status: str
    total_marks: float
    marks_obtained: float
    marks_percentage: float
    accuracy: float
    correct_count: int
    incorrect_count: int
    unanswered_count: int
    avg_response_time_seconds: float
    started_at: datetime
    submitted_at: Optional[datetime]
    time_taken_seconds: int


class ResultQuestionOut(BaseModel):
    question_version_id: UUID
    display_order: int
    question_text: str
    question_type: str
    difficulty: str
    subject_id: UUID
    topic_id: Optional[UUID] = None
    options: List[dict] = Field(default_factory=list)
    selected_option_ids: List[str] = Field(default_factory=list)
    correct_option_ids: List[str] = Field(default_factory=list)
    is_correct: Optional[bool] = None
    marks_awarded: float
    explanation: Optional[str] = None
    time_spent_seconds: int = 0


class ResultDetailOut(ResultOut):
    questions: List[ResultQuestionOut] = Field(default_factory=list)


class AnalyticsItem(BaseModel):
    name: str
    total: int
    correct: int
    incorrect: int
    unanswered: int
    accuracy: float
    marks_obtained: float


class ResultAnalyticsOut(BaseModel):
    result_id: UUID
    attempt_id: UUID
    by_subject: List[AnalyticsItem] = Field(default_factory=list)
    by_topic: List[AnalyticsItem] = Field(default_factory=list)
    by_difficulty: List[AnalyticsItem] = Field(default_factory=list)


AttemptOut.model_rebuild()
