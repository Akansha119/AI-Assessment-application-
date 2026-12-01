"""Assessment repositories: tests, attempts, answers and results."""
from typing import Optional

from sqlalchemy.orm import Session, joinedload, selectinload

from app.models.assessment import (
    StudentAnswer,
    Test,
    TestAttempt,
    TestQuestion,
    TestResult,
)
from app.models.question import Question, QuestionVersion
from app.repositories.base import BaseRepository


class TestRepository(BaseRepository[Test]):
    def __init__(self, db: Session):
        super().__init__(Test, db)

    def _query(
        self,
        exam_id=None,
        status=None,
        published_only: bool = False,
        active_only: bool = False,
    ):
        query = (
            self.db.query(Test)
            .filter(Test.deleted_at.is_(None))
            .options(
                selectinload(Test.questions)
                .joinedload(TestQuestion.version)
                .joinedload(QuestionVersion.options),
                selectinload(Test.questions).joinedload(TestQuestion.version).joinedload(
                    QuestionVersion.question
                ),
            )
        )
        if exam_id is not None:
            query = query.filter(Test.exam_id == exam_id)
        if status is not None:
            query = query.filter(Test.status == status)
        if published_only:
            query = query.filter(Test.status == "published")
        if active_only:
            query = query.filter(Test.is_active.is_(True))
        return query

    def list_filtered(
        self,
        exam_id=None,
        status=None,
        published_only=False,
        active_only=False,
        skip=0,
        limit=100,
    ):
        return (
            self._query(exam_id, status, published_only, active_only)
            .order_by(Test.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    def count_filtered(
        self, exam_id=None, status=None, published_only=False, active_only=False
    ) -> int:
        return self._query(
            exam_id, status, published_only, active_only
        ).count()

    def get_with_questions(self, test_id) -> Optional[Test]:
        return self._query().filter(Test.id == test_id).first()


class TestQuestionRepository(BaseRepository[TestQuestion]):
    def __init__(self, db: Session):
        super().__init__(TestQuestion, db)

    def list_for_test(self, test_id):
        return (
            self.db.query(TestQuestion)
            .filter(TestQuestion.test_id == test_id)
            .order_by(TestQuestion.display_order)
            .all()
        )


class AttemptRepository(BaseRepository[TestAttempt]):
    def __init__(self, db: Session):
        super().__init__(TestAttempt, db)

    def get_with_answers(self, attempt_id) -> Optional[TestAttempt]:
        return (
            self.db.query(TestAttempt)
            .filter(TestAttempt.id == attempt_id)
            .options(
                selectinload(TestAttempt.answers),
                joinedload(TestAttempt.test)
                .selectinload(Test.questions)
                .joinedload(TestQuestion.version)
                .joinedload(QuestionVersion.options),
                joinedload(TestAttempt.test)
                .selectinload(Test.questions)
                .joinedload(TestQuestion.version)
                .joinedload(QuestionVersion.question),
                joinedload(TestAttempt.result),
            )
            .first()
        )

    def get_active(self, student_id, test_id) -> Optional[TestAttempt]:
        return (
            self.db.query(TestAttempt)
            .filter(
                TestAttempt.student_id == student_id,
                TestAttempt.test_id == test_id,
                TestAttempt.status == "in_progress",
            )
            .order_by(TestAttempt.created_at.desc())
            .first()
        )


class AnswerRepository(BaseRepository[StudentAnswer]):
    def __init__(self, db: Session):
        super().__init__(StudentAnswer, db)

    def get_for_attempt(self, attempt_id, version_id) -> Optional[StudentAnswer]:
        return (
            self.db.query(StudentAnswer)
            .filter(
                StudentAnswer.attempt_id == attempt_id,
                StudentAnswer.question_version_id == version_id,
            )
            .first()
        )


class ResultRepository(BaseRepository[TestResult]):
    def __init__(self, db: Session):
        super().__init__(TestResult, db)

    def get_by_attempt(self, attempt_id) -> Optional[TestResult]:
        return (
            self.db.query(TestResult)
            .filter(TestResult.attempt_id == attempt_id)
            .first()
        )

    def _query(self, student_id=None):
        query = (
            self.db.query(TestResult)
            .join(TestAttempt, TestAttempt.id == TestResult.attempt_id)
            .options(joinedload(TestResult.attempt).joinedload(TestAttempt.test))
        )
        if student_id is not None:
            query = query.filter(TestAttempt.student_id == student_id)
        return query

    def list_filtered(self, student_id=None, skip=0, limit=100):
        return (
            self._query(student_id)
            .order_by(TestResult.computed_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    def count_filtered(self, student_id=None) -> int:
        return self._query(student_id).count()

    def get_detail(self, result_id) -> Optional[TestResult]:
        return (
            self._query()
            .filter(TestResult.id == result_id)
            .options(
                joinedload(TestResult.attempt)
                .selectinload(TestAttempt.answers),
                joinedload(TestResult.attempt)
                .joinedload(TestAttempt.test)
                .selectinload(Test.questions)
                .joinedload(TestQuestion.version)
                .joinedload(QuestionVersion.options),
                joinedload(TestResult.attempt)
                .joinedload(TestAttempt.test)
                .selectinload(Test.questions)
                .joinedload(TestQuestion.version)
                .joinedload(QuestionVersion.question),
            )
            .first()
        )


class PublishedVersionRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, version_id) -> Optional[QuestionVersion]:
        return (
            self.db.query(QuestionVersion)
            .filter(
                QuestionVersion.id == version_id,
                QuestionVersion.deleted_at.is_(None),
            )
            .options(
                selectinload(QuestionVersion.options),
                joinedload(QuestionVersion.question),
            )
            .first()
        )

    def select_for_exam(
        self,
        exam_id,
        subject_id=None,
        topic_id=None,
        difficulty=None,
        count=10,
    ):
        query = (
            self.db.query(QuestionVersion)
            .join(Question, Question.id == QuestionVersion.question_id)
            .filter(
                Question.deleted_at.is_(None),
                Question.is_active.is_(True),
                QuestionVersion.deleted_at.is_(None),
                QuestionVersion.published_at.isnot(None),
                Question.status == "published",
                Question.exam_id == exam_id,
            )
        )
        if subject_id is not None:
            query = query.filter(Question.subject_id == subject_id)
        if topic_id is not None:
            query = query.filter(Question.topic_id == topic_id)
        if difficulty is not None:
            query = query.filter(QuestionVersion.difficulty == difficulty)
        return (
            query.options(
                selectinload(QuestionVersion.options),
                joinedload(QuestionVersion.question),
            )
            .order_by(QuestionVersion.created_at.asc(), QuestionVersion.id.asc())
            .limit(count)
            .all()
        )
