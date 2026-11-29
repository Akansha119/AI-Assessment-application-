"""Topic service (hierarchical: topics -> subtopics).

Raises:
    LookupError — referenced topic/parent not found or parent in another subject.
    ValueError  — invalid hierarchy (self-parent, descendant cycle) or topic has children.
"""
from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.topic import Topic
from app.repositories.topic_repository import TopicRepository
from app.schemas.topic import TopicCreate, TopicUpdate


class TopicService:
    def __init__(self, db: Session):
        self.db = db
        self.topics = TopicRepository(db)

    def create(self, topic_in: TopicCreate) -> Topic:
        if topic_in.parent_id is not None:
            parent = self.topics.get(topic_in.parent_id)
            if parent is None:
                raise LookupError("Parent topic not found")
            if parent.subject_id != topic_in.subject_id:
                raise LookupError("Parent topic belongs to a different subject")
        topic = Topic(**topic_in.model_dump())
        self.db.add(topic)
        self.db.commit()
        self.db.refresh(topic)
        return topic

    def get(self, topic_id) -> Optional[Topic]:
        return self.topics.get(topic_id)

    def list_topics(
        self, subject_id, parent_id: Optional = None, skip: int = 0, limit: int = 100
    ) -> List[Topic]:
        return self.topics.get_by_subject(
            subject_id, parent_id=parent_id, skip=skip, limit=limit
        )

    def count_topics(self, subject_id, parent_id: Optional = None) -> int:
        return self.topics.count_by_subject(subject_id, parent_id=parent_id)

    def list_children(self, topic_id, skip: int = 0, limit: int = 100) -> List[Topic]:
        return self.topics.get_by_subject(
            self.topics.get(topic_id).subject_id, parent_id=topic_id, skip=skip, limit=limit
        )

    def update(self, topic_id, topic_in: TopicUpdate) -> Optional[Topic]:
        topic = self.topics.get(topic_id)
        if topic is None:
            return None
        data = topic_in.model_dump(exclude_unset=True)
        if "parent_id" in data and data["parent_id"] is not None:
            if data["parent_id"] == topic.id:
                raise ValueError("A topic cannot be its own parent")
            parent = self.topics.get(data["parent_id"])
            if parent is None:
                raise LookupError("Parent topic not found")
            if parent.subject_id != topic.subject_id:
                raise LookupError("Parent topic belongs to a different subject")
            if self._is_descendant(parent.id, topic.id):
                raise ValueError("Cannot move a topic under one of its own subtopics")
        for field, value in data.items():
            setattr(topic, field, value)
        self.db.add(topic)
        self.db.commit()
        self.db.refresh(topic)
        return topic

    def delete(self, topic_id) -> bool:
        topic = self.topics.get(topic_id)
        if topic is None:
            return False
        has_children = (
            self.db.query(Topic)
            .filter(Topic.parent_id == topic.id, Topic.deleted_at.is_(None))
            .first()
        )
        if has_children:
            raise ValueError("Cannot delete a topic that still has subtopics")
        return self.topics.soft_delete(topic_id)

    def _is_descendant(self, candidate_id, ancestor_id) -> bool:
        """True if candidate_id is ancestor_id itself or one of its descendants."""
        current = self.topics.get(candidate_id)
        depth = 0
        while current is not None and depth < 100:
            if current.id == ancestor_id:
                return True
            if current.parent_id is None:
                return False
            current = self.topics.get(current.parent_id)
            depth += 1
        return False
