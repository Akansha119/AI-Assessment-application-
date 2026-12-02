"""Subject service.

Raises:
    LookupError — referenced subject not found.
    ValueError  — duplicate subject code.
"""
from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.subject import Subject
from app.models.topic import Topic
from app.repositories.subject_repository import SubjectRepository
from app.schemas.subject import SubjectCreate, SubjectUpdate


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _soft_delete_topic_tree(db: Session, topic: Topic) -> None:
    """Soft-delete a topic and all of its descendants."""
    topic.deleted_at = topic.deleted_at or _utcnow()
    db.add(topic)
    children = (
        db.query(Topic)
        .filter(Topic.parent_id == topic.id, Topic.deleted_at.is_(None))
        .all()
    )
    for child in children:
        _soft_delete_topic_tree(db, child)


class SubjectService:
    def __init__(self, db: Session):
        self.db = db
        self.subjects = SubjectRepository(db)

    def create(self, subject_in: SubjectCreate) -> Subject:
        if self.subjects.get_by_code(subject_in.code):
            raise ValueError("Subject code already exists")
        subject = Subject(**subject_in.model_dump())
        self.db.add(subject)
        self.db.commit()
        self.db.refresh(subject)
        return subject

    def get(self, subject_id) -> Optional[Subject]:
        return self.subjects.get(subject_id)

    def get_by_code(self, code: str) -> Optional[Subject]:
        return self.subjects.get_by_code(code)

    def list_subjects(
        self, skip: int = 0, limit: int = 100, state: str = "active"
    ) -> List[Subject]:
        return self.subjects.get_multi_state(state, skip=skip, limit=limit)

    def count_subjects(self, state: str = "active") -> int:
        return self.subjects.count_state(state)

    def update(self, subject_id, subject_in: SubjectUpdate) -> Optional[Subject]:
        subject = self.subjects.get(subject_id)
        if subject is None:
            return None
        data = subject_in.model_dump(exclude_unset=True)
        if "code" in data and data["code"] != subject.code:
            clash = self.subjects.get_by_code(data["code"])
            if clash:
                raise ValueError("Subject code already exists")
        for field, value in data.items():
            setattr(subject, field, value)
        self.db.add(subject)
        self.db.commit()
        self.db.refresh(subject)
        return subject

    def deactivate(self, subject_id) -> bool:
        subject = self.subjects.get(subject_id)
        if subject is None:
            return False
        subject.deleted_at = _utcnow()
        self.db.add(subject)
        # Cascade soft deletion so orphaned topics never surface in listings.
        for topic in (
            self.db.query(Topic)
            .filter(Topic.subject_id == subject.id, Topic.deleted_at.is_(None))
            .all()
        ):
            _soft_delete_topic_tree(self.db, topic)
        self.db.commit()
        return True

    def restore(self, subject_id) -> Optional[Subject]:
        subject = self.subjects.get_any(subject_id)
        if subject is None:
            return None
        if subject.deleted_at is not None and self.subjects.get_by_code(subject.code):
            raise ValueError(
                "An active subject with this code already exists; rename or "
                "deactivate it before restoring"
            )
        subject.deleted_at = None
        self.db.add(subject)
        for topic in (
            self.db.query(Topic)
            .filter(Topic.subject_id == subject.id, Topic.deleted_at.is_not(None))
            .all()
        ):
            topic.deleted_at = None
            self.db.add(topic)
        self.db.commit()
        self.db.refresh(subject)
        return subject
