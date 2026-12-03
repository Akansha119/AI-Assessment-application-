"""Analytics schemas: student aggregates and admin overview."""
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.assessment import AnalyticsItem


class TrendPoint(BaseModel):
    result_id: UUID
    attempt_id: UUID
    test_id: UUID
    test_title: str
    exam_name: Optional[str] = None
    student_name: Optional[str] = None
    submitted_at: Optional[datetime] = None
    marks_obtained: float
    total_marks: float
    marks_percentage: float
    accuracy: float
    correct_count: int
    incorrect_count: int
    unanswered_count: int
    time_taken_seconds: int
    avg_response_time_seconds: float


class ExamAnalytics(BaseModel):
    exam_id: Optional[UUID] = None
    name: str
    tests: int = 0
    results: int = 0
    marks_obtained: float = 0.0
    total_marks: float = 0.0
    marks_percentage: float = 0.0
    accuracy: float = 0.0


class StudentAnalyticsOut(BaseModel):
    student_id: UUID
    tests_taken: int = 0
    total_marks: float = 0.0
    marks_obtained: float = 0.0
    marks_percentage: float = 0.0
    accuracy: float = 0.0
    correct_count: int = 0
    incorrect_count: int = 0
    unanswered_count: int = 0
    total_time_seconds: int = 0
    avg_response_time_seconds: float = 0.0
    repeated_mistakes: int = 0
    strongest_topic: Optional[str] = None
    weakest_topic: Optional[str] = None
    by_subject: List[AnalyticsItem] = Field(default_factory=list)
    by_topic: List[AnalyticsItem] = Field(default_factory=list)
    by_difficulty: List[AnalyticsItem] = Field(default_factory=list)
    by_exam: List[ExamAnalytics] = Field(default_factory=list)
    trend: List[TrendPoint] = Field(default_factory=list)


class AdminAnalyticsOut(BaseModel):
    students: int = 0
    tests: int = 0
    attempts: int = 0
    results: int = 0
    average_marks_percentage: float = 0.0
    average_accuracy: float = 0.0
    average_time_seconds: float = 0.0
    by_exam: List[ExamAnalytics] = Field(default_factory=list)
    recent_results: List[TrendPoint] = Field(default_factory=list)
