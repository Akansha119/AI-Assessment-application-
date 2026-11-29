"""Question bank repository queries."""
from typing import Optional

from sqlalchemy.orm import Session, joinedload, selectinload

from app.models.question import (
    Question,
    QuestionEmbedding,
    QuestionOption,
    QuestionReview,
    QuestionSource,
    QuestionVersion,
)
from app.repositories.base import BaseRepository


class QuestionRepository(BaseRepository[Question]):
    def __init__(self, db: Session):
        super().__init__(Question, db)

    def _filtered(
        self,
        exam_id=None,
        subject_id=None,
        topic_id=None,
        status=None,
        difficulty=None,
        only_published: bool = False,
    ):
        query = self.db.query(Question).filter(Question.deleted_at.is_(None))
        if exam_id is not None:
            query = query.filter(Question.exam_id == exam_id)
        if subject_id is not None:
            query = query.filter(Question.subject_id == subject_id)
        if topic_id is not None:
            query = query.filter(Question.topic_id == topic_id)
        if only_published:
            query = query.filter(Question.status == "published")
        elif status is not None:
            query = query.filter(Question.status == status)
        if difficulty is not None:
            query = query.join(
                QuestionVersion, Question.current_version_id == QuestionVersion.id
            ).filter(QuestionVersion.difficulty == difficulty)
        return query

    def list_questions(self, skip: int = 0, limit: int = 100, **filters):
        return (
            self._filtered(**filters)
            .options(
                selectinload(Question.current_version).selectinload(
                    QuestionVersion.options
                ),
                selectinload(Question.current_version).selectinload(
                    QuestionVersion.sources
                ),
            )
            .order_by(Question.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    def count_questions(self, **filters) -> int:
        return self._filtered(**filters).count()

    def get_with_current(self, question_id):
        return (
            self.db.query(Question)
            .options(
                selectinload(Question.current_version).selectinload(
                    QuestionVersion.options
                ),
                selectinload(Question.current_version).selectinload(
                    QuestionVersion.sources
                ),
            )
            .filter(Question.id == question_id, Question.deleted_at.is_(None))
            .first()
        )


class QuestionVersionRepository(BaseRepository[QuestionVersion]):
    def __init__(self, db: Session):
        super().__init__(QuestionVersion, db)

    def list_by_question(self, question_id, skip: int = 0, limit: int = 100):
        return (
            self.db.query(QuestionVersion)
            .filter(
                QuestionVersion.question_id == question_id,
                QuestionVersion.deleted_at.is_(None),
            )
            .options(
                selectinload(QuestionVersion.options),
                selectinload(QuestionVersion.sources),
            )
            .order_by(QuestionVersion.version_number.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    def count_by_question(self, question_id) -> int:
        return (
            self.db.query(QuestionVersion)
            .filter(
                QuestionVersion.question_id == question_id,
                QuestionVersion.deleted_at.is_(None),
            )
            .count()
        )

    def get_with_details(self, version_id):
        return (
            self.db.query(QuestionVersion)
            .options(
                selectinload(QuestionVersion.options),
                selectinload(QuestionVersion.sources),
            )
            .filter(
                QuestionVersion.id == version_id,
                QuestionVersion.deleted_at.is_(None),
            )
            .first()
        )

    def next_version_number(self, question_id) -> int:
        latest = (
            self.db.query(QuestionVersion)
            .filter(QuestionVersion.question_id == question_id)
            .order_by(QuestionVersion.version_number.desc())
            .first()
        )
        return (latest.version_number + 1) if latest else 1

    def comparable_versions(self, exam_id, exclude_version_id=None):
        """Versions considered for duplicate detection (everything but rejected)."""
        query = (
            self.db.query(QuestionVersion)
            .join(Question, QuestionVersion.question_id == Question.id)
            .filter(
                Question.exam_id == exam_id,
                Question.deleted_at.is_(None),
                QuestionVersion.deleted_at.is_(None),
                QuestionVersion.approval_status != "rejected",
            )
        )
        if exclude_version_id is not None:
            query = query.filter(QuestionVersion.id != exclude_version_id)
        return query.all()


class QuestionOptionRepository(BaseRepository[QuestionOption]):
    def __init__(self, db: Session):
        super().__init__(QuestionOption, db)


class QuestionSourceRepository(BaseRepository[QuestionSource]):
    def __init__(self, db: Session):
        super().__init__(QuestionSource, db)


class QuestionEmbeddingRepository(BaseRepository[QuestionEmbedding]):
    def __init__(self, db: Session):
        super().__init__(QuestionEmbedding, db)

    def get_by_version(self, version_id) -> Optional[QuestionEmbedding]:
        return (
            self.db.query(QuestionEmbedding)
            .filter(
                QuestionEmbedding.version_id == version_id,
                QuestionEmbedding.deleted_at.is_(None),
            )
            .first()
        )


class QuestionReviewRepository(BaseRepository[QuestionReview]):
    def __init__(self, db: Session):
        super().__init__(QuestionReview, db)

    def _filtered(self, decision=None, exam_id=None, version_id=None):
        query = self.db.query(QuestionReview).filter(
            QuestionReview.deleted_at.is_(None)
        )
        if decision is not None:
            query = query.filter(QuestionReview.decision == decision)
        if exam_id is not None or version_id is not None:
            query = query.join(
                QuestionVersion, QuestionReview.version_id == QuestionVersion.id
            )
            if exam_id is not None:
                query = query.join(
                    Question, QuestionVersion.question_id == Question.id
                ).filter(Question.exam_id == exam_id)
            if version_id is not None:
                query = query.filter(QuestionReview.version_id == version_id)
        return query

    def list_reviews(self, skip: int = 0, limit: int = 100, **filters):
        return (
            self._filtered(**filters)
            .options(
                joinedload(QuestionReview.version).joinedload(
                    QuestionVersion.question
                ),
                joinedload(QuestionReview.version).selectinload(
                    QuestionVersion.options
                ),
            )
            .order_by(QuestionReview.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    def count_reviews(self, **filters) -> int:
        return self._filtered(**filters).count()

    def get_with_version(self, review_id):
        return (
            self.db.query(QuestionReview)
            .options(
                joinedload(QuestionReview.version).joinedload(
                    QuestionVersion.question
                ),
                joinedload(QuestionReview.version).selectinload(
                    QuestionVersion.options
                ),
            )
            .filter(
                QuestionReview.id == review_id,
                QuestionReview.deleted_at.is_(None),
            )
            .first()
        )

    def list_by_version(self, version_id):
        return (
            self.db.query(QuestionReview)
            .filter(
                QuestionReview.version_id == version_id,
                QuestionReview.deleted_at.is_(None),
            )
            .order_by(QuestionReview.created_at)
            .all()
        )
