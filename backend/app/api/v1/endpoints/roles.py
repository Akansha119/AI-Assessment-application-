"""Role endpoints."""
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session
from uuid import UUID

from app.core.database import get_db
from app.core.dependencies import require_roles
from app.models.role import Role
from app.models.user import User
from app.schemas.role import RoleCreate, RoleOut, RoleUpdate
from app.services.user_service import UserService

router = APIRouter()


def get_user_service(db: Session = Depends(get_db)) -> UserService:
    return UserService(db)


@router.get("", response_model=List[RoleOut])
def list_roles(
    response: Response,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    service: UserService = Depends(get_user_service),
    current_user: User = Depends(require_roles("administrator")),
):
    items = service.roles.get_multi(skip=skip, limit=limit)
    response.headers["X-Total-Count"] = str(service.roles.count())
    return items


@router.post("", response_model=RoleOut, status_code=status.HTTP_201_CREATED)
def create_role(
    role_in: RoleCreate,
    service: UserService = Depends(get_user_service),
    current_user: User = Depends(require_roles("administrator")),
):
    if service.roles.get_by_name(role_in.name):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Role already exists")
    role = Role(name=role_in.name, description=role_in.description, is_system=False)
    service.db.add(role)
    service.db.commit()
    service.db.refresh(role)
    return role


@router.get("/{role_id}", response_model=RoleOut)
def get_role(
    role_id: UUID,
    service: UserService = Depends(get_user_service),
    current_user: User = Depends(require_roles("administrator")),
):
    role = service.roles.get(role_id)
    if not role:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role not found")
    return role


@router.patch("/{role_id}", response_model=RoleOut)
def update_role(
    role_id: UUID,
    role_in: RoleUpdate,
    service: UserService = Depends(get_user_service),
    current_user: User = Depends(require_roles("administrator")),
):
    role = service.roles.get(role_id)
    if role is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role not found")
    fields = role_in.model_dump(exclude_unset=True)
    new_name = fields.get("name")
    if new_name and new_name != role.name:
        if role.is_system:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="System roles cannot be renamed",
            )
        if service.roles.get_by_name(new_name):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail="Role already exists"
            )
        role.name = new_name
    if "description" in fields:
        role.description = fields["description"]
    service.db.add(role)
    service.db.commit()
    service.db.refresh(role)
    return role


@router.delete("/{role_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_role(
    role_id: UUID,
    service: UserService = Depends(get_user_service),
    current_user: User = Depends(require_roles("administrator")),
):
    role = service.roles.get(role_id)
    if role is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role not found")
    if role.is_system:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="System roles cannot be deleted",
        )
    if role.users:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Remove this role from all users before deleting it",
        )
    service.roles.soft_delete(role_id)
    return None
