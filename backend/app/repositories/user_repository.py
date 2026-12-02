"""User repository."""
from typing import Optional

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.role import Role
from app.models.user import User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    def __init__(self, db: Session):
        super().__init__(User, db)

    def get_by_email(self, email: str) -> Optional[User]:
        return (
            self.db.query(User)
            .filter(User.email == email, User.deleted_at.is_(None))
            .first()
        )

    def _search_query(self, q=None, role=None, is_active=None):
        query = self.db.query(User).filter(User.deleted_at.is_(None))
        if q:
            term = f"%{q.strip()}%"
            query = query.filter(
                or_(User.email.ilike(term), User.display_alias.ilike(term))
            )
        if role:
            query = query.filter(User.roles.any(Role.name == role))
        if is_active is not None:
            query = query.filter(User.is_active.is_(is_active))
        return query

    def search(
        self,
        *,
        q=None,
        role=None,
        is_active=None,
        skip: int = 0,
        limit: int = 100,
    ):
        return (
            self._search_query(q, role, is_active)
            .order_by(User.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    def count_search(self, *, q=None, role=None, is_active=None) -> int:
        return self._search_query(q, role, is_active).count()
