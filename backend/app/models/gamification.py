"""Gamification models: badge definitions, awards and practice streaks."""
import uuid
from datetime import date, datetime
from typing import Optional

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, BaseModel


class Badge(Base, BaseModel):
    __tablename__ = "badges"

    code: Mapped[str] = mapped_column(String(50), nullable=False, unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    icon: Mapped[str] = mapped_column(String(50), nullable=False, default="award")
    category: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    criteria_type: Mapped[str] = mapped_column(String(40), nullable=False)
    threshold: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    min_tests: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_system: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class BadgeAward(Base, BaseModel):
    __tablename__ = "badge_awards"
    __table_args__ = (
        UniqueConstraint("student_id", "badge_id", name="uq_badge_awards_student_badge"),
    )

    student_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    badge_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("badges.id", ondelete="CASCADE"), nullable=False, index=True
    )
    awarded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    source_type: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    source_id: Mapped[Optional[uuid.UUID]] = mapped_column(nullable=True)
    detail: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    badge = relationship("Badge")


class Streak(Base, BaseModel):
    __tablename__ = "streaks"
    __table_args__ = (UniqueConstraint("student_id", name="uq_streaks_student"),)

    student_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    current_streak: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    longest_streak: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_practice_days: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_practice_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
