"""User endpoints."""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session
from uuid import UUID

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_roles
from app.models.user import User
from app.schemas.role import RoleOut
from app.schemas.user import (
    RoleAssignment,
    UserAdminCreate,
    UserOut,
    UserUpdate,
    UserWithRoles,
)
from app.services.user_service import UserService

router = APIRouter()


def get_user_service(db: Session = Depends(get_db)) -> UserService:
    return UserService(db)


def _is_admin(user: User) -> bool:
    return "administrator" in {role.name for role in user.roles}


@router.post("", response_model=UserWithRoles, status_code=status.HTTP_201_CREATED)
def create_user(
    user_in: UserAdminCreate,
    service: UserService = Depends(get_user_service),
    current_user: User = Depends(require_roles("administrator")),
):
    try:
        return service.create_user(user_in)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.get("", response_model=List[UserWithRoles])
def list_users(
    response: Response,
    q: Optional[str] = Query(default=None, description="Search email or alias"),
    role: Optional[str] = Query(default=None, description="Filter by role name"),
    is_active: Optional[bool] = Query(default=None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    service: UserService = Depends(get_user_service),
    current_user: User = Depends(require_roles("administrator")),
):
    items = service.list_users(
        skip=skip, limit=limit, q=q, role=role, is_active=is_active
    )
    response.headers["X-Total-Count"] = str(
        service.count_users(q=q, role=role, is_active=is_active)
    )
    return items


@router.get("/{user_id}", response_model=UserWithRoles)
def get_user(
    user_id: UUID,
    service: UserService = Depends(get_user_service),
    current_user: User = Depends(get_current_user),
):
    user = service.get(user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if current_user.id != user_id and "administrator" not in {r.name for r in current_user.roles}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")
    return user


@router.patch("/{user_id}", response_model=UserOut)
def update_user(
    user_id: UUID,
    user_in: UserUpdate,
    service: UserService = Depends(get_user_service),
    current_user: User = Depends(get_current_user),
):
    user = service.get(user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    admin = _is_admin(current_user)
    if current_user.id != user_id and not admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")
    fields = user_in.model_dump(exclude_unset=True)
    if not admin and ({"is_active", "password"} & fields.keys()):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only administrators can change active status or passwords",
        )
    if user_id == current_user.id and fields.get("is_active") is False:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You cannot deactivate your own account",
        )
    try:
        return service.update(user_id, user_in)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@router.get("/{user_id}/roles", response_model=List[RoleOut])
def list_user_roles(
    user_id: UUID,
    service: UserService = Depends(get_user_service),
    current_user: User = Depends(get_current_user),
):
    if current_user.id != user_id and not _is_admin(current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")
    user = service.get(user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user.roles


@router.post("/{user_id}/roles", response_model=UserWithRoles)
def assign_user_role(
    user_id: UUID,
    payload: RoleAssignment,
    service: UserService = Depends(get_user_service),
    current_user: User = Depends(require_roles("administrator")),
):
    try:
        return service.assign_role_by_id(user_id, payload.role_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.delete("/{user_id}/roles/{role_id}", response_model=UserWithRoles)
def remove_user_role(
    user_id: UUID,
    role_id: UUID,
    service: UserService = Depends(get_user_service),
    current_user: User = Depends(require_roles("administrator")),
):
    if user_id == current_user.id:
        role = service.roles.get(role_id)
        if role is not None and role.name == "administrator":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="You cannot remove your own administrator role",
            )
    try:
        return service.remove_role_by_id(user_id, role_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def deactivate_user(
    user_id: UUID,
    service: UserService = Depends(get_user_service),
    current_user: User = Depends(require_roles("administrator")),
):
    service.deactivate(user_id)
    return None
