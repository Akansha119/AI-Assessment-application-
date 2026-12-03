"""AI generation job and tutor conversation repositories."""
from sqlalchemy.orm import Session

from app.models.ai import AIConversation, AIMessage, AIQuestionGenerationJob
from app.repositories.base import BaseRepository


class GenerationJobRepository(BaseRepository[AIQuestionGenerationJob]):
    def __init__(self, db: Session):
        super().__init__(AIQuestionGenerationJob, db)

    def list_jobs(self, skip: int = 0, limit: int = 50):
        return (
            self.db.query(AIQuestionGenerationJob)
            .filter(AIQuestionGenerationJob.deleted_at.is_(None))
            .order_by(AIQuestionGenerationJob.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )


class ConversationRepository(BaseRepository[AIConversation]):
    def __init__(self, db: Session):
        super().__init__(AIConversation, db)

    def list_for_user(self, user_id, skip: int = 0, limit: int = 50):
        return (
            self.db.query(AIConversation)
            .filter(
                AIConversation.user_id == user_id,
                AIConversation.deleted_at.is_(None),
            )
            .order_by(AIConversation.last_message_at.desc().nullslast())
            .offset(skip)
            .limit(limit)
            .all()
        )

    def get_for_user(self, conversation_id, user_id):
        return (
            self.db.query(AIConversation)
            .filter(
                AIConversation.id == conversation_id,
                AIConversation.user_id == user_id,
                AIConversation.deleted_at.is_(None),
            )
            .first()
        )


class MessageRepository(BaseRepository[AIMessage]):
    def __init__(self, db: Session):
        super().__init__(AIMessage, db)

    def list_for_conversation(self, conversation_id):
        return (
            self.db.query(AIMessage)
            .filter(
                AIMessage.conversation_id == conversation_id,
                AIMessage.deleted_at.is_(None),
            )
            .order_by(AIMessage.created_at)
            .all()
        )
