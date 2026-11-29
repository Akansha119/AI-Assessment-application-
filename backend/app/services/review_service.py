"""Human review workflow service (queue, decisions, history).

Raises:
    LookupError — review/version not found.
    ValueError  — review already decided.
"""
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.models.question import QuestionReview, QuestionVersion
from app.repositories.question_repository import (
    QuestionRepository,
    QuestionReviewRepository,
    QuestionVersionRepository,
)
from app.schemas.question import QuestionVersionOut, ReviewOut


class ReviewService:
    def __init__(self, db: Session):
        self.db = db
        self.reviews = QuestionReviewRepository(db)
        self.versions = QuestionVersionRepository(db)
        self.questions = QuestionRepository(db)

    def to_out(
        self,
        review: QuestionReview,
        version: Optional[QuestionVersion] = None,
        question=None,
    ) -> ReviewOut:
        version = version or review.version
        question = question or (version.question if version else None)
        return ReviewOut(
            id=review.id,
            version_id=review.version_id,
            reviewer_id=review.reviewer_id,
            decision=review.decision,
            notes=review.notes,
            reviewed_at=review.reviewed_at,
            created_at=review.created_at,
            question_id=question.id if question else None,
            exam_id=question.exam_id if question else None,
            question_text=version.question_text if version else None,
            version_number=version.version_number if version else None,
            version=QuestionVersionOut.model_validate(version) if version else None,
        )

    def queue(self, skip: int = 0, limit: int = 100, **filters):
        return self.reviews.list_reviews(skip=skip, limit=limit, **filters)

    def count_queue(self, **filters) -> int:
        return self.reviews.count_reviews(**filters)

    def get(self, review_id) -> Optional[QuestionReview]:
        return self.reviews.get_with_version(review_id)

    def decide(self, review_id, decision_in, reviewer) -> ReviewOut:
        review = self.reviews.get_with_version(review_id)
        if review is None:
            raise LookupError("Review not found")
        if review.decision != "pending":
            raise ValueError("This review has already been decided")
        version = review.version
        if version is None:
            raise LookupError("Question version not found")
        question = version.question
        now = datetime.now(timezone.utc)

        review.decision = decision_in.decision
        review.notes = decision_in.notes
        review.reviewer_id = getattr(reviewer, "id", None)
        review.reviewed_at = now
        version.reviewer_id = getattr(reviewer, "id", None)

        if decision_in.decision == "approved":
            version.approval_status = "approved"
            version.approved_at = now
            if decision_in.publish:
                version.published_at = now
                version.is_current = True
                question.status = "published"
                question.current_version_id = version.id
                self.db.query(QuestionVersion).filter(
                    QuestionVersion.question_id == question.id,
                    QuestionVersion.id != version.id,
                ).update(
                    {QuestionVersion.is_current: False},
                    synchronize_session=False,
                )
            elif question.status != "published":
                question.status = "approved"
        elif decision_in.decision == "rejected":
            version.approval_status = "rejected"
            if question.status != "published":
                question.status = "rejected"
        else:
            version.approval_status = "changes_requested"
            if question.status != "published":
                question.status = "changes_requested"

        self.db.add_all([review, version, question])
        self.db.commit()
        self.db.refresh(review)
        return self.to_out(review, version=version, question=question)

    def history(self, review_id) -> list[ReviewOut]:
        review = self.reviews.get(review_id)
        if review is None:
            raise LookupError("Review not found")
        version = self.versions.get_with_details(review.version_id)
        question = self.questions.get(version.question_id) if version else None
        return [
            self.to_out(item, version=version, question=question)
            for item in self.reviews.list_by_version(review.version_id)
        ]
