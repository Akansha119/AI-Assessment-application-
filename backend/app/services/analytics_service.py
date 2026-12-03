"""Deterministic analytics computed from stored attempts and results."""
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.assessment import Test, TestAttempt, TestResult
from app.models.role import Role
from app.models.user import User
from app.repositories.assessment_repository import ResultRepository
from app.repositories.exam_repository import ExamRepository
from app.repositories.user_repository import UserRepository
from app.schemas.analytics import (
    AdminAnalyticsOut,
    ExamAnalytics,
    StudentAnalyticsOut,
    TrendPoint,
)
from app.schemas.assessment import AnalyticsItem
from app.services.assessment_service import AssessmentService

MAX_RESULTS = 1000


def _aware(value: Optional[datetime]) -> Optional[datetime]:
    if value is None:
        return None
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def _percentage(numerator: float, denominator: float) -> float:
    return round(numerator / denominator * 100, 2) if denominator else 0.0


def _new_bucket(name: str) -> dict:
    return {
        "name": name,
        "total": 0,
        "correct": 0,
        "incorrect": 0,
        "unanswered": 0,
        "marks": 0.0,
    }


def _add_to_bucket(store: dict, key, name: str, question) -> None:
    entry = store.setdefault(key, _new_bucket(name))
    entry["total"] += 1
    if question.is_correct is None:
        entry["unanswered"] += 1
    elif question.is_correct:
        entry["correct"] += 1
    else:
        entry["incorrect"] += 1
    entry["marks"] += question.marks_awarded


def _buckets_to_items(store: dict) -> list[AnalyticsItem]:
    items = []
    for entry in store.values():
        answered = entry["correct"] + entry["incorrect"]
        items.append(
            AnalyticsItem(
                name=entry["name"],
                total=entry["total"],
                correct=entry["correct"],
                incorrect=entry["incorrect"],
                unanswered=entry["unanswered"],
                accuracy=_percentage(entry["correct"], answered),
                marks_obtained=round(entry["marks"], 2),
            )
        )
    return sorted(items, key=lambda item: (-item.total, item.name))


def _new_exam_entry(name: str) -> dict:
    return {
        "name": name,
        "test_ids": set(),
        "results": 0,
        "marks": 0.0,
        "total": 0.0,
        "correct": 0,
        "answered": 0,
    }


def _add_to_exam(store: dict, exam_id, name: str, result: TestResult) -> None:
    entry = store.setdefault(exam_id, _new_exam_entry(name))
    entry["test_ids"].add(str(result.attempt.test_id))
    entry["results"] += 1
    entry["marks"] += result.marks_obtained
    entry["total"] += result.total_marks
    entry["correct"] += result.correct_count
    entry["answered"] += result.correct_count + result.incorrect_count


def _exams_to_items(store: dict) -> list[ExamAnalytics]:
    items = [
        ExamAnalytics(
            exam_id=key,
            name=entry["name"],
            tests=len(entry["test_ids"]),
            results=entry["results"],
            marks_obtained=round(entry["marks"], 2),
            total_marks=round(entry["total"], 2),
            marks_percentage=_percentage(entry["marks"], entry["total"]),
            accuracy=_percentage(entry["correct"], entry["answered"]),
        )
        for key, entry in store.items()
    ]
    return sorted(items, key=lambda item: (-item.results, item.name))


class AnalyticsService:
    def __init__(self, db: Session):
        self.db = db
        self.results = ResultRepository(db)
        self.exams = ExamRepository(db)
        self.users = UserRepository(db)
        self.assessment = AssessmentService(db)

    def _student_results(self, student_id: UUID) -> list[TestResult]:
        return self.results.list_filtered(
            student_id=student_id, skip=0, limit=MAX_RESULTS
        )

    def _exam_name(self, exam_id) -> str:
        exam = self.exams.get(exam_id) if exam_id else None
        return exam.name if exam else "Unknown exam"

    def _trend_point(
        self, result: TestResult, student_name: Optional[str] = None
    ) -> TrendPoint:
        attempt = result.attempt
        test = attempt.test
        started = _aware(attempt.started_at)
        submitted = _aware(attempt.submitted_at)
        time_taken = 0
        if started and submitted:
            time_taken = max(0, int((submitted - started).total_seconds()))
        return TrendPoint(
            result_id=result.id,
            attempt_id=result.attempt_id,
            test_id=test.id,
            test_title=test.title,
            exam_name=self._exam_name(test.exam_id),
            student_name=student_name,
            submitted_at=attempt.submitted_at or result.computed_at,
            marks_obtained=result.marks_obtained,
            total_marks=result.total_marks,
            marks_percentage=_percentage(result.marks_obtained, result.total_marks),
            accuracy=result.accuracy,
            correct_count=result.correct_count,
            incorrect_count=result.incorrect_count,
            unanswered_count=result.unanswered_count,
            time_taken_seconds=time_taken,
            avg_response_time_seconds=result.avg_response_time_seconds,
        )

    def student_analytics(self, student_id: UUID) -> StudentAnalyticsOut:
        results = self._student_results(student_id)
        subject_store: dict = {}
        topic_store: dict = {}
        difficulty_store: dict = {}
        exam_store: dict = {}
        mistake_counts: dict = {}
        subject_names: dict = {}
        topic_names: dict = {}
        trend: list[TrendPoint] = []

        total_marks = 0.0
        marks_obtained = 0.0
        correct = incorrect = unanswered = 0
        total_time = 0
        response_times = []

        for result in results:
            attempt = result.attempt
            test = attempt.test
            total_marks += result.total_marks
            marks_obtained += result.marks_obtained
            correct += result.correct_count
            incorrect += result.incorrect_count
            unanswered += result.unanswered_count
            response_times.append(result.avg_response_time_seconds)
            point = self._trend_point(result)
            total_time += point.time_taken_seconds
            trend.append(point)
            _add_to_exam(
                exam_store,
                test.exam_id,
                self._exam_name(test.exam_id),
                result,
            )

            for question in self.assessment._result_questions(result):
                if question.subject_id not in subject_names:
                    subject = self.assessment.subjects.get(question.subject_id)
                    subject_names[question.subject_id] = (
                        subject.name if subject else "Unknown subject"
                    )
                _add_to_bucket(
                    subject_store,
                    question.subject_id,
                    subject_names[question.subject_id],
                    question,
                )

                if question.topic_id is None:
                    topic_key, topic_name = "none", "Unassigned"
                else:
                    if question.topic_id not in topic_names:
                        topic = self.assessment.topics.get(question.topic_id)
                        topic_names[question.topic_id] = (
                            topic.name if topic else "Unknown topic"
                        )
                    topic_key = question.topic_id
                    topic_name = topic_names[question.topic_id]
                _add_to_bucket(topic_store, topic_key, topic_name, question)
                _add_to_bucket(
                    difficulty_store,
                    question.difficulty,
                    question.difficulty.title(),
                    question,
                )

                if question.is_correct is False:
                    key = str(question.question_version_id)
                    mistake_counts[key] = mistake_counts.get(key, 0) + 1

        by_topic = _buckets_to_items(topic_store)
        strongest = weakest = None
        if by_topic:
            strongest = max(by_topic, key=lambda item: (item.accuracy, item.name)).name
            weakest = min(by_topic, key=lambda item: (item.accuracy, item.name)).name

        trend.sort(key=lambda point: point.submitted_at or datetime.min)
        return StudentAnalyticsOut(
            student_id=student_id,
            tests_taken=len(results),
            total_marks=round(total_marks, 2),
            marks_obtained=round(marks_obtained, 2),
            marks_percentage=_percentage(marks_obtained, total_marks),
            accuracy=_percentage(correct, correct + incorrect),
            correct_count=correct,
            incorrect_count=incorrect,
            unanswered_count=unanswered,
            total_time_seconds=total_time,
            avg_response_time_seconds=(
                round(sum(response_times) / len(response_times), 1)
                if response_times
                else 0.0
            ),
            repeated_mistakes=sum(1 for count in mistake_counts.values() if count >= 2),
            strongest_topic=strongest,
            weakest_topic=weakest,
            by_subject=_buckets_to_items(subject_store),
            by_topic=by_topic,
            by_difficulty=_buckets_to_items(difficulty_store),
            by_exam=_exams_to_items(exam_store),
            trend=trend,
        )

    def admin_overview(self) -> AdminAnalyticsOut:
        results = self.results.list_filtered(skip=0, limit=MAX_RESULTS)
        exam_store: dict = {}
        total_marks = 0.0
        marks_obtained = 0.0
        correct = incorrect = 0
        total_time = 0

        for result in results:
            total_marks += result.total_marks
            marks_obtained += result.marks_obtained
            correct += result.correct_count
            incorrect += result.incorrect_count
            point = self._trend_point(result)
            total_time += point.time_taken_seconds
            _add_to_exam(
                exam_store,
                result.attempt.test.exam_id,
                self._exam_name(result.attempt.test.exam_id),
                result,
            )

        student_count = (
            self.db.query(User)
            .join(User.roles)
            .filter(Role.name == "student", User.deleted_at.is_(None))
            .count()
        )
        test_count = (
            self.db.query(Test).filter(Test.deleted_at.is_(None)).count()
        )
        attempt_count = (
            self.db.query(TestAttempt)
            .filter(TestAttempt.deleted_at.is_(None))
            .count()
        )

        recent = []
        for result in results[:10]:
            student = self.users.get_any(result.attempt.student_id)
            recent.append(
                self._trend_point(
                    result,
                    student_name=(
                        student.display_alias or student.email
                        if student
                        else "Unknown student"
                    ),
                )
            )

        return AdminAnalyticsOut(
            students=student_count,
            tests=test_count,
            attempts=attempt_count,
            results=len(results),
            average_marks_percentage=_percentage(marks_obtained, total_marks),
            average_accuracy=_percentage(correct, correct + incorrect),
            average_time_seconds=(
                round(total_time / len(results), 1) if results else 0.0
            ),
            by_exam=_exams_to_items(exam_store),
            recent_results=recent,
        )
