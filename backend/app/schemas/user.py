"""User schemas."""
from datetime import datetime
from typing import List, Optional, Union
from uuid import UUID

from pydantic import BaseModel, EmailStr, ConfigDict, field_validator


class UserBase(BaseModel):
    email: EmailStr
    display_alias: Optional[str] = None


class UserCreate(UserBase):
    password: str


class UserOut(UserBase):
    id: UUID
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UserUpdate(BaseModel):
    display_alias: Optional[str] = None
    is_active: Optional[bool] = None


class UserWithRoles(UserOut):
    roles: List[str] = []

    @field_validator("roles", mode="before")
    @classmethod
    def _role_names(cls, value: object) -> List[str]:
        if not value:
            return []
        names: List[str] = []
        for item in value:  # type: ignore[union-attr]
            if isinstance(item, str):
                names.append(item)
            else:
                name = getattr(item, "name", None)
                if name:
                    names.append(str(name))
        return names
