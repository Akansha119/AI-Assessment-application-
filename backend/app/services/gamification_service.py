"""Deterministic gamification: streaks, badges and leaderboards.

Gamification never changes scoring or correctness. Awards are derived from
stored results and practice dates, so they can be recomputed safely.
"""
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from typing import Iterable, List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.assessment import Test, TestAttempt, TestResult
from app.models.gamification import Badge, BadgeAward, Streak
from app.models.user import User
from app.repositories.assessment_repository import ResultRepository
from app.repositories.exam_repository import ExamRepository
from app.schemas.gamification import (
    BadgeAwardOut,
    BadgeCreate,
    BadgeOut,
    BadgeStatusOut,
    BadgeUpdate,
    GamificationSummaryOut,
    LeaderboardEntry,
    LeaderboardOut,
    RecomputeOut,
    StreakOut,
)

MAX_RESULTS = 5000

BADGE_DEFINITIONS = [
    {
        "code": "first_steps",
        "name": "First Steps",
        "description": "Complete your first test.",
        "icon": "flag",
        "category": "completion",
        "criteria_type": "tests_completed",
        "threshold": 1,
        "min_tests": 0,
        "display_order": 10,
    },
    {
        "code": "getting_going",
        "name": "Getting Going",
        "description": "Complete five tests.",
        "icon": "zap",
        "category": "completion",
        "criteria_type": "tests_completed",
        "threshold": 5,
        "min_tests": 0,
        "display_order": 20,
    },
    {
        "code": "dedicated",
        "name": "Dedicated",
        "description": "Complete ten tests.",
        "icon": "medal",
        "category": "completion",
        "criteria_type": "tests_completed",
        "threshold": 10,
        "min_tests": 0,
        "display_order": 30,
    },
    {
        "code": "accuracy_70",
        "name": "Sharp Shooter",
        "description": "Reach 70% overall accuracy over at least three tests.",
        "icon": "target",
        "category": "accuracy",
        "criteria_type": "accuracy",
        "threshold": 70,
        "min_tests": 3,
        "display_order": 40,
    },
    {
        "code": "accuracy_85",
        "name": "Precision",
        "description": "Reach 85% overall accuracy over at least five tests.",
        "icon": "crosshair",
        "category": "accuracy",
        "criteria_type": "accuracy",
        "threshold": 85,
        "min_tests": 5,
        "display_order": 50,
    },
    {
        "code": "perfect_score",
        "name": "Perfect Score",
        "description": "Score 100% on a completed test.",
        "icon": "star",
        "category": "special",
        "criteria_type": "perfect_score",
        "threshold": 100,
        "min_tests": 0,
        "display_order": 60,
    },
    {
        "code": "improver_10",
        "name": "On the Rise",
        "description": "Improve your marks percentage by 10 points between tests.",
        "icon": "trending-up",
        "category": "improvement",
        "criteria_type": "improvement",
        "threshold": 10,
        "min_tests": 2,
        "display_order": 70,
    },
    {
        "code": "streak_3",
        "name": "Three in a Row",
        "description": "Practise on three consecutive days.",
        "icon": "flame",
        "category": "consistency",
        "criteria_type": "streak",
        "threshold": 3,
        "min_tests": 0,
        "display_order": 80,
    },
    {
        "code": "streak_7",
        "name": "Week Warrior",
        "description": "Practise on seven consecutive days.",
        "icon": "flame",
        "category": "consistency",
        "criteria_type": "streak",
        "threshold": 7,
        "min_tests": 0,
        "display_order": 90,
    },
    {
        "code": "practice_10",
        "name": "Consistent Learner",
        "description": "Practise on ten different days.",
        "icon": "calendar-check",
        "category": "consistency",
        "criteria_type": "practice_days",
        "threshold": 10,
        "min_tests": 0,
        "display_order": 100,
    },
]


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _aware(value: Optional[datetime]) -> Optional[datetime]:
    if value is None:
        return None
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def _percentage(numerator: float, denominator: float) -> float:
    return round(numerator / denominator * 100, 2) if denominator else 0.0


class GamificationService:
    def __init__(self, db: Session):
        self.db = db
        self.results = ResultRepository(db)
        self.exams = ExamRepository(db)

    # ---------- badges ----------
    def ensure_default_badges(self) -> None:
        existing = {
            badge.code
            for badge in self.db.query(Badge).filter(Badge.code.in_(
                [item["code"] for item in BADGE_DEFINITIONS]
            )).all()
        }
        created = False
        for item in BADGE_DEFINITIONS:
            if item["code"] in existing:
                continue
            self.db.add(Badge(**item, is_system=True, is_active=True))
            created = True
        if created:
            self.db.commit()

    def list_badges(self, user) -> List[BadgeStatusOut]:
        self.ensure_default_badges()
        awards = {
            award.badge_id: award
            for award in self.db.query(BadgeAward).filter(
                BadgeAward.student_id == user.id,
                BadgeAward.deleted_at.is_(None),
            ).all()
        }
        badges = (
            self.db.query(Badge)
            .filter(Badge.deleted_at.is_(None), Badge.is_active.is_(True))
            .order_by(Badge.display_order, Badge.name)
            .all()
        )
        return [
            BadgeStatusOut(
                **BadgeOut.model_validate(badge).model_dump(),
                awarded=badge.id in awards,
                awarded_at=awards[badge.id].awarded_at if badge.id in awards else None,
            )
            for badge in badges
        ]

    def list_awards(self, student_id) -> List[BadgeAwardOut]:
        awards = (
            self.db.query(BadgeAward)
            .filter(
                BadgeAward.student_id == student_id,
                BadgeAward.deleted_at.is_(None),
            )
            .order_by(BadgeAward.awarded_at.desc())
            .all()
        )
        return [BadgeAwardOut.model_validate(award) for award in awards]

    def create_badge(self, payload: BadgeCreate) -> Badge:
        self.ensure_default_badges()
        if self.db.query(Badge).filter(Badge.code == payload.code).first():
            raise ValueError("A badge with this code already exists")
        badge = Badge(**payload.model_dump(), is_system=False)
        self.db.add(badge)
        self.db.commit()
        self.db.refresh(badge)
        return badge

    def update_badge(self, badge_id, payload: BadgeUpdate) -> Badge:
        badge = self.db.query(Badge).filter(
            Badge.id == badge_id, Badge.deleted_at.is_(None)
        ).first()
        if badge is None:
            raise LookupError("Badge not found")
        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(badge, field, value)
        self.db.add(badge)
        self.db.commit()
        self.db.refresh(badge)
        return badge

    def delete_badge(self, badge_id) -> bool:
        badge = self.db.query(Badge).filter(
            Badge.id == badge_id, Badge.deleted_at.is_(None)
        ).first()
        if badge is None:
            return False
        badge.deleted_at = _utcnow()
        badge.is_active = False
        self.db.add(badge)
        self.db.commit()
        return True

    # ---------- streaks ----------
    def _result_dates(self, student_id) -> List[date]:
        results = self.results.list_filtered(student_id=student_id, limit=MAX_RESULTS)
        dates = set()
        for result in results:
            submitted = _aware(result.attempt.submitted_at or result.computed_at)
            if submitted:
                dates.add(submitted.date())
        return sorted(dates)

    def _streak_values(self, dates: List[date]) -> dict:
        if not dates:
            return {
                "current_streak": 0,
                "longest_streak": 0,
                "total_practice_days": 0,
                "last_practice_date": None,
            }
        longest = current_run = 1
        for previous, current in zip(dates, dates[1:]):
            if current == previous + timedelta(days=1):
                current_run += 1
                longest = max(longest, current_run)
            else:
                current_run = 1
        today = _utcnow().date()
        if dates[-1] >= today - timedelta(days=1):
            current = current_run
        else:
            current = 0
        return {
            "current_streak": current,
            "longest_streak": longest,
            "total_practice_days": len(dates),
            "last_practice_date": dates[-1],
        }

    def _rebuild_streak(self, student_id) -> Streak:
        values = self._streak_values(self._result_dates(student_id))
        streak = self.db.query(Streak).filter(Streak.student_id == student_id).first()
        if streak is None:
            streak = Streak(student_id=student_id)
            self.db.add(streak)
        for field, value in values.items():
            setattr(streak, field, value)
        self.db.flush()
        return streak

    def get_streak(self, student_id) -> StreakOut:
        streak = self.db.query(Streak).filter(Streak.student_id == student_id).first()
        if streak is None:
            values = self._streak_values(self._result_dates(student_id))
            return StreakOut(student_id=student_id, **values)
        return StreakOut.model_validate(streak)

    # ---------- awards ----------
    def _metrics(self, student_id, results: List[TestResult], streak: Streak) -> dict:
        total_tests = len(results)
        total_marks = sum(result.total_marks for result in results)
        marks_obtained = sum(result.marks_obtained for result in results)
        correct = sum(result.correct_count for result in results)
        answered = sum(
            result.correct_count + result.incorrect_count for result in results
        )
        ordered = sorted(
            results,
            key=lambda result: _aware(result.computed_at) or datetime.min.replace(tzinfo=timezone.utc),
        )
        percentages = [
            _percentage(result.marks_obtained, result.total_marks) for result in ordered
        ]
        improvement = max(
            (
                round(current - previous, 2)
                for previous, current in zip(percentages, percentages[1:])
            ),
            default=0.0,
        )
        return {
            "total_tests": total_tests,
            "marks_percentage": _percentage(marks_obtained, total_marks),
            "accuracy": _percentage(correct, answered),
            "improvement": improvement,
            "perfect_score": any(
                result.total_marks > 0
                and result.accuracy >= 100
                and result.marks_obtained >= result.total_marks
                for result in results
            ),
            "longest_streak": streak.longest_streak,
            "practice_days": streak.total_practice_days,
        }

    def _eligible(self, badge: Badge, metrics: dict) -> bool:
        if badge.criteria_type == "tests_completed":
            return metrics["total_tests"] >= badge.threshold
        if badge.criteria_type == "accuracy":
            return (
                metrics["total_tests"] >= max(badge.min_tests, 1)
                and metrics["accuracy"] >= badge.threshold
            )
        if badge.criteria_type == "perfect_score":
            return metrics["perfect_score"]
        if badge.criteria_type == "streak":
            return metrics["longest_streak"] >= badge.threshold
        if badge.criteria_type == "improvement":
            return (
                metrics["total_tests"] >= max(badge.min_tests, 2)
                and metrics["improvement"] >= badge.threshold
            )
        if badge.criteria_type == "practice_days":
            return metrics["practice_days"] >= badge.threshold
        return False

    def _award_eligible(
        self, student_id, source_result: Optional[TestResult] = None
    ) -> List[BadgeAward]:
        self.ensure_default_badges()
        results = self.results.list_filtered(student_id=student_id, limit=MAX_RESULTS)
        streak = self._rebuild_streak(student_id)
        metrics = self._metrics(student_id, results, streak)
        awarded_ids = {
            row[0]
            for row in self.db.query(BadgeAward.badge_id).filter(
                BadgeAward.student_id == student_id,
                BadgeAward.deleted_at.is_(None),
            ).all()
        }
        badges = (
            self.db.query(Badge)
            .filter(Badge.deleted_at.is_(None), Badge.is_active.is_(True))
            .order_by(Badge.display_order, Badge.name)
            .all()
        )
        now = _utcnow()
        new_awards = []
        for badge in badges:
            if badge.id in awarded_ids or not self._eligible(badge, metrics):
                continue
            award = BadgeAward(
                student_id=student_id,
                badge_id=badge.id,
                awarded_at=now,
                source_type="result" if source_result else "recompute",
                source_id=source_result.id if source_result else None,
                detail=f"{badge.name}: {badge.description}",
            )
            self.db.add(award)
            new_awards.append(award)
        self.db.flush()
        return new_awards

    def record_result(self, result: TestResult) -> List[BadgeAward]:
        student_id = result.attempt.student_id
        awards = self._award_eligible(student_id, source_result=result)
        self.db.commit()
        return awards

    def recompute_all(self) -> RecomputeOut:
        student_ids = [
            row[0]
            for row in self.db.query(TestAttempt.student_id)
            .join(TestResult, TestResult.attempt_id == TestAttempt.id)
            .distinct()
            .all()
        ]
        granted = 0
        for student_id in student_ids:
            granted += len(self._award_eligible(student_id))
        self.db.commit()
        return RecomputeOut(students_processed=len(student_ids), awards_granted=granted)

    # ---------- leaderboards ----------
    def _leaderboard_stats(self, exam_id=None) -> dict:
        query = self.results._query()
        if exam_id is not None:
            query = query.join(
                Test, Test.id == TestAttempt.test_id
            ).filter(Test.exam_id == exam_id)
        results = query.order_by(TestResult.computed_at).limit(MAX_RESULTS).all()
        stats = defaultdict(
            lambda: {
                "tests": 0,
                "total_marks": 0.0,
                "marks": 0.0,
                "correct": 0,
                "answered": 0,
                "percentages": [],
            }
        )
        for result in results:
            student_id = result.attempt.student_id
            entry = stats[student_id]
            entry["tests"] += 1
            entry["total_marks"] += result.total_marks
            entry["marks"] += result.marks_obtained
            entry["correct"] += result.correct_count
            entry["answered"] += result.correct_count + result.incorrect_count
            entry["percentages"].append(
                _percentage(result.marks_obtained, result.total_marks)
            )
        return stats

    def leaderboard(
        self, *, exam_id=None, category: str = "overall", limit: int = 10
    ) -> LeaderboardOut:
        if exam_id is not None and self.exams.get(exam_id) is None:
            raise LookupError("Exam not found")
        stats = self._leaderboard_stats(exam_id)
        student_ids = list(stats.keys())
        users = {
            user.id: user
            for user in self.db.query(User).filter(User.id.in_(student_ids)).all()
        } if student_ids else {}
        streaks = {
            streak.student_id: streak
            for streak in self.db.query(Streak).filter(
                Streak.student_id.in_(student_ids)
            ).all()
        } if student_ids else {}

        rows = []
        for student_id, entry in stats.items():
            percentages = entry["percentages"]
            improvement = max(
                (
                    round(current - previous, 2)
                    for previous, current in zip(percentages, percentages[1:])
                ),
                default=0.0,
            )
            user = users.get(student_id)
            streak = streaks.get(student_id)
            rows.append(
                {
                    "student_id": student_id,
                    "display_alias": (
                        user.display_alias if user and user.display_alias else "Student"
                    ),
                    "tests": entry["tests"],
                    "marks_percentage": _percentage(
                        entry["marks"], entry["total_marks"]
                    ),
                    "accuracy": _percentage(entry["correct"], entry["answered"]),
                    "improvement": improvement,
                    "current_streak": streak.current_streak if streak else 0,
                    "total_practice_days": (
                        streak.total_practice_days if streak else 0
                    ),
                }
            )

        keys = {
            "overall": lambda row: (
                -row["marks_percentage"],
                -row["accuracy"],
                -row["tests"],
                row["display_alias"],
            ),
            "accuracy": lambda row: (
                -row["accuracy"],
                -row["tests"],
                -row["marks_percentage"],
                row["display_alias"],
            ),
            "improvement": lambda row: (
                -row["improvement"],
                -row["marks_percentage"],
                row["display_alias"],
            ),
            "consistency": lambda row: (
                -row["current_streak"],
                -row["total_practice_days"],
                -row["marks_percentage"],
                row["display_alias"],
            ),
        }
        rows.sort(key=keys.get(category, keys["overall"]))
        entries = [
            LeaderboardEntry(
                rank=index + 1,
                display_alias=row["display_alias"],
                tests=row["tests"],
                marks_percentage=row["marks_percentage"],
                accuracy=row["accuracy"],
                improvement=row["improvement"],
                current_streak=row["current_streak"],
            )
            for index, row in enumerate(rows[:limit])
        ]
        return LeaderboardOut(
            exam_id=exam_id,
            category=category,
            generated_at=_utcnow(),
            entries=entries,
        )

    def summary(self, user) -> GamificationSummaryOut:
        return GamificationSummaryOut(
            streak=self.get_streak(user.id),
            awards=self.list_awards(user.id),
            badges=self.list_badges(user),
        )
