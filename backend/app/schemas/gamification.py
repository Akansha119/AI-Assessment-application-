"""Gamification schemas: badges, awards, streaks and leaderboards."""
from datetime import date, datetime
from typing import List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

BadgeCategory = Literal[
    "completion", "accuracy", "improvement", "consistency", "special"
]
CriteriaType = Literal[
    "tests_completed",
    "accuracy",
    "perfect_score",
    "streak",
    "improvement",
    "practice_days",
]
LeaderboardCategory = Literal["overall", "accuracy", "improvement", "consistency"]


class BadgeOut(BaseModel):
    id: UUID
    code: str
    name: str
    description: str
    icon: str
    category: str
    criteria_type: str
    threshold: float
    min_tests: int
    display_order: int
    is_active: bool
    is_system: bool

    model_config = ConfigDict(from_attributes=True)


class BadgeStatusOut(BadgeOut):
    awarded: bool = False
    awarded_at: Optional[datetime] = None


class BadgeCreate(BaseModel):
    code: str = Field(min_length=2, max_length=50, pattern=r"^[a-z][a-z0-9_]*$")
    name: str = Field(min_length=2, max_length=120)
    description: str = Field(min_length=2, max_length=1000)
    icon: str = Field(default="award", max_length=50)
    category: BadgeCategory = "special"
    criteria_type: CriteriaType
    threshold: float = Field(default=1.0, ge=0)
    min_tests: int = Field(default=0, ge=0)
    display_order: int = Field(default=100, ge=0)
    is_active: bool = True


class BadgeUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    description: Optional[str] = Field(default=None, min_length=2, max_length=1000)
    icon: Optional[str] = Field(default=None, max_length=50)
    category: Optional[BadgeCategory] = None
    criteria_type: Optional[CriteriaType] = None
    threshold: Optional[float] = Field(default=None, ge=0)
    min_tests: Optional[int] = Field(default=None, ge=0)
    display_order: Optional[int] = Field(default=None, ge=0)
    is_active: Optional[bool] = None


class BadgeAwardOut(BaseModel):
    id: UUID
    badge: BadgeOut
    awarded_at: datetime
    source_type: Optional[str]
    source_id: Optional[UUID]
    detail: Optional[str]

    model_config = ConfigDict(from_attributes=True)


class StreakOut(BaseModel):
    student_id: UUID
    current_streak: int
    longest_streak: int
    total_practice_days: int
    last_practice_date: Optional[date]

    model_config = ConfigDict(from_attributes=True)


class LeaderboardEntry(BaseModel):
    rank: int
    display_alias: str
    tests: int
    marks_percentage: float
    accuracy: float
    improvement: float
    current_streak: int


class LeaderboardOut(BaseModel):
    exam_id: Optional[UUID] = None
    category: str
    generated_at: datetime
    entries: List[LeaderboardEntry] = Field(default_factory=list)


class GamificationSummaryOut(BaseModel):
    streak: StreakOut
    awards: List[BadgeAwardOut] = Field(default_factory=list)
    badges: List[BadgeStatusOut] = Field(default_factory=list)


class RecomputeOut(BaseModel):
    students_processed: int
    awards_granted: int
