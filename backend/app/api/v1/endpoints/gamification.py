"""Gamification endpoints: badges, streaks, summary and leaderboards."""
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_roles
from app.models.user import User
from app.schemas.gamification import (
    BadgeAwardOut,
    BadgeCreate,
    BadgeOut,
    BadgeStatusOut,
    BadgeUpdate,
    GamificationSummaryOut,
    LeaderboardCategory,
    LeaderboardOut,
    RecomputeOut,
    StreakOut,
)
from app.services.gamification_service import GamificationService

router = APIRouter()


def get_service(db: Session = Depends(get_db)) -> GamificationService:
    return GamificationService(db)


@router.get("/badges", response_model=List[BadgeStatusOut])
def list_badges(
    service: GamificationService = Depends(get_service),
    current_user: User = Depends(get_current_user),
):
    return service.list_badges(current_user)


@router.get("/badges/awarded", response_model=List[BadgeAwardOut])
def list_awarded_badges(
    service: GamificationService = Depends(get_service),
    current_user: User = Depends(get_current_user),
):
    return service.list_awards(current_user.id)


@router.post("/badges", response_model=BadgeOut, status_code=status.HTTP_201_CREATED)
def create_badge(
    payload: BadgeCreate,
    service: GamificationService = Depends(get_service),
    current_user: User = Depends(require_roles("administrator")),
):
    try:
        return service.create_badge(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@router.patch("/badges/{badge_id}", response_model=BadgeOut)
def update_badge(
    badge_id: UUID,
    payload: BadgeUpdate,
    service: GamificationService = Depends(get_service),
    current_user: User = Depends(require_roles("administrator")),
):
    try:
        return service.update_badge(badge_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.delete("/badges/{badge_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_badge(
    badge_id: UUID,
    service: GamificationService = Depends(get_service),
    current_user: User = Depends(require_roles("administrator")),
):
    if not service.delete_badge(badge_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Badge not found"
        )


@router.get("/streaks", response_model=StreakOut)
def my_streak(
    service: GamificationService = Depends(get_service),
    current_user: User = Depends(get_current_user),
):
    return service.get_streak(current_user.id)


@router.get("/summary", response_model=GamificationSummaryOut)
def my_summary(
    service: GamificationService = Depends(get_service),
    current_user: User = Depends(get_current_user),
):
    return service.summary(current_user)


@router.get("/leaderboards", response_model=LeaderboardOut)
def leaderboards(
    exam_id: Optional[UUID] = None,
    category: LeaderboardCategory = "overall",
    limit: int = Query(10, ge=1, le=100),
    service: GamificationService = Depends(get_service),
    current_user: User = Depends(get_current_user),
):
    try:
        return service.leaderboard(exam_id=exam_id, category=category, limit=limit)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.post("/recompute", response_model=RecomputeOut)
def recompute_gamification(
    service: GamificationService = Depends(get_service),
    current_user: User = Depends(require_roles("administrator")),
):
    return service.recompute_all()
