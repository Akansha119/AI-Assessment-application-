"""User service."""
from typing import List, Optional

from sqlalchemy.orm import Session

from app.core.security import get_password_hash
from app.models.role import Role
from app.models.user import User
from app.models.user_role import UserRole
from app.repositories.role_repository import RoleRepository
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserUpdate


class UserService:
    def __init__(self, db: Session):
        self.db = db
        self.users = UserRepository(db)
        self.roles = RoleRepository(db)

    def get(self, user_id) -> Optional[User]:
        return self.users.get(user_id)

    def get_by_email(self, email: str) -> Optional[User]:
        return self.users.get_by_email(email)

    def list_users(
        self,
        skip: int = 0,
        limit: int = 100,
        *,
        q: Optional[str] = None,
        role: Optional[str] = None,
        is_active: Optional[bool] = None,
    ) -> List[User]:
        return self.users.search(
            q=q, role=role, is_active=is_active, skip=skip, limit=limit
        )

    def count_users(
        self,
        *,
        q: Optional[str] = None,
        role: Optional[str] = None,
        is_active: Optional[bool] = None,
    ) -> int:
        return self.users.count_search(q=q, role=role, is_active=is_active)

    def create_user(self, user_in) -> User:
        if self.users.get_by_email(user_in.email):
            raise ValueError("Email already registered")
        role = self.roles.get_by_name(user_in.role)
        if role is None:
            raise LookupError("Role not found")
        user = User(
            email=user_in.email,
            password_hash=get_password_hash(user_in.password),
            display_alias=user_in.display_alias,
            is_active=user_in.is_active,
        )
        self.db.add(user)
        self.db.flush()
        self.db.add(UserRole(user_id=user.id, role_id=role.id))
        self.db.commit()
        self.db.refresh(user)
        return user

    def update(self, user_id, user_in: UserUpdate) -> Optional[User]:
        user = self.users.get(user_id)
        if not user:
            return None
        data = user_in.model_dump(exclude_unset=True)
        if "email" in data:
            existing = self.users.get_by_email(data["email"])
            if existing is not None and existing.id != user.id:
                raise ValueError("Email already registered")
        password = data.pop("password", None)
        if password:
            user.password_hash = get_password_hash(password)
        for field, value in data.items():
            setattr(user, field, value)
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def count_role_users(self, role_name: str) -> int:
        return (
            self.db.query(User)
            .join(User.roles)
            .filter(
                Role.name == role_name,
                User.deleted_at.is_(None),
                User.is_active.is_(True),
            )
            .count()
        )

    def assign_role_by_id(self, user_id, role_id):
        user = self.users.get(user_id)
        if user is None:
            raise LookupError("User not found")
        role = self.roles.get(role_id)
        if role is None:
            raise LookupError("Role not found")
        if role not in user.roles:
            user.roles.append(role)
            self.db.add(user)
            self.db.commit()
            self.db.refresh(user)
        return user

    def remove_role_by_id(self, user_id, role_id):
        user = self.users.get(user_id)
        if user is None:
            raise LookupError("User not found")
        role = self.roles.get(role_id)
        if role is None:
            raise LookupError("Role not found")
        if role.name == "administrator":
            if self.count_role_users("administrator") <= 1:
                raise ValueError("At least one administrator must remain")
        if role in user.roles:
            user.roles = [item for item in user.roles if item.id != role.id]
            self.db.add(user)
            self.db.commit()
            self.db.refresh(user)
        return user

    def deactivate(self, user_id) -> bool:
        return self.users.soft_delete(user_id)

    def assign_role(self, user_id, role_name: str) -> bool:
        user = self.users.get(user_id)
        role = self.roles.get_by_name(role_name)
        if not user or not role:
            return False
        if role in user.roles:
            return True
        user.roles.append(role)
        self.db.add(user)
        self.db.commit()
        return True

    def remove_role(self, user_id, role_name: str) -> bool:
        user = self.users.get(user_id)
        role = self.roles.get_by_name(role_name)
        if not user or not role:
            return False
        user.roles = [r for r in user.roles if r.id != role.id]
        self.db.add(user)
        self.db.commit()
        return True
