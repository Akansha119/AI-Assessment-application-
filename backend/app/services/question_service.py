"""Question bank service: creation, immutable versions, publication.

Raises:
    LookupError — exam/subject/topic/source/chunk not found.
    ValueError  — invalid options, immutable version, or invalid transition.
"""
from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.question import (
    Question,
    QuestionEmbedding,
    QuestionOption,
    QuestionReview,
    QuestionSource,
    QuestionVersion,
)
from app.repositories.exam_repository import ExamRepository
from app.repositories.question_repository import (
    QuestionEmbeddingRepository,
    QuestionRepository,
    QuestionReviewRepository,
    QuestionVersionRepository,
)
from app.repositories.source_repository import SourceChunkRepository, SourceRepository
from app.repositories.subject_repository import SubjectRepository
from app.repositories.topic_repository import TopicRepository
from app.schemas.question import (
    QuestionCreate,
    QuestionOptionIn,
    QuestionOptionPublic,
    QuestionPublicOut,
    QuestionUpdate,
    QuestionVersionCreate,
)
from app.services.duplicate_service import DuplicateService
from app.services.embedding_service import embedding_service

EDITABLE_STATUSES = ("draft", "changes_requested")


class QuestionService:
    def __init__(self, db: Session):
        self.db = db
        self.questions = QuestionRepository(db)
        self.versions = QuestionVersionRepository(db)
        self.embeddings = QuestionEmbeddingRepository(db)
        self.reviews = QuestionReviewRepository(db)
        self.exams = ExamRepository(db)
        self.subjects = SubjectRepository(db)
        self.topics = TopicRepository(db)
        self.sources = SourceRepository(db)
        self.chunks = SourceChunkRepository(db)
        self.duplicates = DuplicateService(db)

    # ---------- validation ----------
    def _validate_chain(self, exam_id, subject_id, topic_id) -> None:
        if self.exams.get(exam_id) is None:
            raise LookupError("Exam not found")
        if self.subjects.get(subject_id) is None:
            raise LookupError("Subject not found")
        if topic_id is not None:
            topic = self.topics.get(topic_id)
            if topic is None:
                raise LookupError("Topic not found")
            if topic.subject_id != subject_id:
                raise ValueError("Topic does not belong to the given subject")

    def _validate_options(
        self, question_type: str, options: List[QuestionOptionIn]
    ) -> None:
        if question_type == "true_false" and len(options) != 2:
            raise ValueError("True/false questions require exactly two options")
        if question_type in ("mcq_single", "mcq_multi") and len(options) < 2:
            raise ValueError("At least two options are required")
        labels = [option.option_id for option in options]
        if len(set(labels)) != len(labels):
            raise ValueError("Option labels must be unique")
        correct = [option for option in options if option.is_correct]
        if question_type in ("mcq_single", "true_false") and len(correct) != 1:
            raise ValueError("Exactly one option must be marked correct")
        if question_type == "mcq_multi" and len(correct) < 1:
            raise ValueError("At least one option must be marked correct")

    def _validate_sources(self, sources) -> None:
        for item in sources:
            if self.sources.get(item.source_id) is None:
                raise LookupError("Source not found")
            if item.source_chunk_id is not None:
                chunk = self.chunks.get(item.source_chunk_id)
                if chunk is None:
                    raise LookupError("Source chunk not found")
                if chunk.source_id != item.source_id:
                    raise ValueError("Source chunk belongs to a different source")

    # ---------- helpers ----------
    def _set_options(self, version: QuestionVersion, options: List[QuestionOptionIn]):
        self.db.query(QuestionOption).filter(
            QuestionOption.version_id == version.id
        ).delete(synchronize_session=False)
        self.db.flush()
        self.db.expire(version, ["options"])
        for index, option in enumerate(options):
            self.db.add(
                QuestionOption(
                    version_id=version.id,
                    option_id=option.option_id,
                    option_text=option.option_text,
                    is_correct=option.is_correct,
                    display_order=(
                        option.display_order
                        if option.display_order is not None
                        else index
                    ),
                )
            )

    def _set_sources(self, version: QuestionVersion, sources) -> None:
        self.db.query(QuestionSource).filter(
            QuestionSource.version_id == version.id
        ).delete(synchronize_session=False)
        self.db.flush()
        self.db.expire(version, ["sources"])
        now = datetime.now(timezone.utc)
        for item in sources:
            self.db.add(
                QuestionSource(
                    version_id=version.id,
                    source_id=item.source_id,
                    source_chunk_id=item.source_chunk_id,
                    page_section=item.page_section,
                    excerpt=item.excerpt,
                    retrieval_timestamp=now,
                )
            )

    def _store_embedding(self, version: QuestionVersion) -> None:
        vector = embedding_service.embed(version.question_text)
        record = self.embeddings.get_by_version(version.id)
        payload = embedding_service.to_json(vector)
        if record is None:
            self.db.add(
                QuestionEmbedding(
                    version_id=version.id,
                    embedding=payload,
                    model=embedding_service.model_name,
                )
            )
        else:
            record.embedding = payload
            record.model = embedding_service.model_name
            self.db.add(record)

    # ---------- creation / editing ----------
    def create(self, data: QuestionCreate, user) -> Question:
        self._validate_chain(data.exam_id, data.subject_id, data.topic_id)
        self._validate_options(data.question_type, data.options)
        self._validate_sources(data.sources)

        question = Question(
            exam_id=data.exam_id,
            subject_id=data.subject_id,
            topic_id=data.topic_id,
            category=data.category,
            question_type=data.question_type,
            status="draft",
            created_by=getattr(user, "id", None),
        )
        self.db.add(question)
        self.db.commit()
        self.db.refresh(question)

        version = QuestionVersion(
            question_id=question.id,
            version_number=1,
            question_text=data.question_text,
            explanation=data.explanation,
            difficulty=data.difficulty,
            correct_answer=data.correct_answer,
            approval_status="draft",
            is_current=True,
            created_by=getattr(user, "id", None),
        )
        self.db.add(version)
        self.db.commit()
        self.db.refresh(version)
        self._set_options(version, data.options)
        self._set_sources(version, data.sources)
        question.current_version_id = version.id
        self.db.add(question)
        self._store_embedding(version)
        self.db.commit()
        return self.questions.get_with_current(question.id)

    def update_draft(self, question_id, data: QuestionUpdate, user) -> Question:
        question = self.questions.get_with_current(question_id)
        if question is None:
            raise LookupError("Question not found")
        version = question.current_version
        if version is None:
            raise LookupError("Question has no current version")
        if version.approval_status not in EDITABLE_STATUSES:
            raise ValueError(
                "Only draft or correction-requested versions can be edited; "
                "create a new version instead"
            )
        payload = data.model_dump(exclude_unset=True)
        for field in ("question_text", "explanation", "difficulty", "correct_answer"):
            if field in payload:
                setattr(version, field, payload[field])
        if data.options is not None:
            self._validate_options(question.question_type, data.options)
            self._set_options(version, data.options)
        if data.sources is not None:
            self._validate_sources(data.sources)
            self._set_sources(version, data.sources)
        self.db.add(version)
        self._store_embedding(version)
        self.db.commit()
        return self.questions.get_with_current(question_id)

    def add_version(self, question_id, data: QuestionVersionCreate, user):
        question = self.questions.get(question_id)
        if question is None:
            raise LookupError("Question not found")
        self._validate_options(question.question_type, data.options)
        self._validate_sources(data.sources)
        self.db.query(QuestionVersion).filter(
            QuestionVersion.question_id == question.id
        ).update({QuestionVersion.is_current: False}, synchronize_session=False)
        version = QuestionVersion(
            question_id=question.id,
            version_number=self.versions.next_version_number(question.id),
            question_text=data.question_text,
            explanation=data.explanation,
            difficulty=data.difficulty,
            correct_answer=data.correct_answer,
            approval_status="draft",
            is_current=True,
            created_by=getattr(user, "id", None),
        )
        self.db.add(version)
        self.db.commit()
        self.db.refresh(version)
        self._set_options(version, data.options)
        self._set_sources(version, data.sources)
        question.current_version_id = version.id
        if question.status == "published":
            question.status = "pending"
        self.db.add(question)
        self._store_embedding(version)
        self.db.commit()
        if data.submit_for_review:
            self.submit(question.id)
        return self.versions.get_with_details(version.id)

    def submit(self, question_id) -> QuestionReview:
        question = self.questions.get_with_current(question_id)
        if question is None:
            raise LookupError("Question not found")
        version = question.current_version
        if version is None:
            raise LookupError("Question has no current version")
        if version.approval_status not in EDITABLE_STATUSES:
            raise ValueError("Only draft versions can be submitted for review")
        version.approval_status = "pending"
        review = QuestionReview(version_id=version.id, decision="pending")
        if question.status != "published":
            question.status = "pending"
        self.db.add_all([version, review, question])
        self.db.commit()
        self.db.refresh(review)
        return review

    def publish(self, question_id, user):
        question = self.questions.get_with_current(question_id)
        if question is None:
            raise LookupError("Question not found")
        version = question.current_version
        if version is None:
            raise LookupError("Question has no current version")
        now = datetime.now(timezone.utc)
        version.approval_status = "approved"
        version.approved_at = now
        version.published_at = now
        version.reviewer_id = getattr(user, "id", None)
        version.is_current = True
        question.status = "published"
        question.current_version_id = version.id
        self.db.query(QuestionVersion).filter(
            QuestionVersion.question_id == question.id,
            QuestionVersion.id != version.id,
        ).update({QuestionVersion.is_current: False}, synchronize_session=False)
        pending = (
            self.db.query(QuestionReview)
            .filter(
                QuestionReview.version_id == version.id,
                QuestionReview.decision == "pending",
                QuestionReview.deleted_at.is_(None),
            )
            .all()
        )
        for review in pending:
            review.decision = "approved"
            review.notes = review.notes or "Published directly by administrator"
            review.reviewer_id = getattr(user, "id", None)
            review.reviewed_at = now
            self.db.add(review)
        self.db.add_all([version, question])
        self.db.commit()
        return self.questions.get_with_current(question.id)

    # ---------- reads ----------
    def list_admin(self, skip: int = 0, limit: int = 100, **filters):
        return self.questions.list_questions(skip=skip, limit=limit, **filters)

    def count_admin(self, **filters) -> int:
        return self.questions.count_questions(**filters)

    def list_public(self, skip: int = 0, limit: int = 100, **filters):
        return self.questions.list_questions(
            skip=skip, limit=limit, only_published=True, **filters
        )

    def count_public(self, **filters) -> int:
        return self.questions.count_questions(only_published=True, **filters)

    def get_admin(self, question_id):
        return self.questions.get_with_current(question_id)

    def get_public(self, question_id):
        question = self.questions.get_with_current(question_id)
        if question is None or question.status != "published":
            return None
        return question

    def to_public(self, question: Question) -> QuestionPublicOut:
        version = question.current_version
        return QuestionPublicOut(
            id=question.id,
            exam_id=question.exam_id,
            subject_id=question.subject_id,
            topic_id=question.topic_id,
            question_type=question.question_type,
            difficulty=version.difficulty,
            question_text=version.question_text,
            version_number=version.version_number,
            options=[
                QuestionOptionPublic.model_validate(option)
                for option in version.options
            ],
        )

    def duplicate_check(self, question_id, payload) -> dict:
        question = self.questions.get(question_id)
        if question is None:
            raise LookupError("Question not found")
        text = payload.question_text
        exclude = None
        if text is None:
            version = self.versions.get_with_details(question.current_version_id)
            if version is None:
                raise LookupError("Question has no current version")
            text = version.question_text
            exclude = version.id
        return self.duplicates.check(
            question.exam_id,
            text,
            exclude_version_id=exclude,
            threshold=payload.threshold,
            limit=payload.limit,
        )
