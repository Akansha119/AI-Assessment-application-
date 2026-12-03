"""Analytics endpoints: personal aggregates and admin overview."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_roles
from app.models.user import User
from app.schemas.analytics import AdminAnalyticsOut, StudentAnalyticsOut
from app.services.analytics_service import AnalyticsService

router = APIRouter()


def get_service(db: Session = Depends(get_db)) -> AnalyticsService:
    return AnalyticsService(db)


def _is_admin(user: User) -> bool:
    return "administrator" in {role.name for role in user.roles}


@router.get("/me", response_model=StudentAnalyticsOut)
def my_analytics(
    service: AnalyticsService = Depends(get_service),
    current_user: User = Depends(get_current_user),
):
    return service.student_analytics(current_user.id)


@router.get("/students/{student_id}", response_model=StudentAnalyticsOut)
def student_analytics(
    student_id: UUID,
    service: AnalyticsService = Depends(get_service),
    current_user: User = Depends(get_current_user),
):
    if current_user.id != student_id and not _is_admin(current_user):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Student not found"
        )
    if service.users.get_any(student_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Student not found"
        )
    return service.student_analytics(student_id)


@router.get("/overview", response_model=AdminAnalyticsOut)
def overview(
    service: AnalyticsService = Depends(get_service),
    current_user: User = Depends(require_roles("administrator")),
):
    return service.admin_overview()
