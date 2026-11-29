"""Human review workflow endpoints."""
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_roles
from app.models.user import User
from app.schemas.question import ReviewDecisionIn, ReviewOut
from app.services.review_service import ReviewService

router = APIRouter()

reviewers = require_roles("administrator", "question_reviewer")


def get_review_service(db: Session = Depends(get_db)) -> ReviewService:
    return ReviewService(db)


@router.get("", response_model=List[ReviewOut])
def list_reviews(
    response: Response,
    decision: Optional[str] = Query(default="pending"),
    exam_id: Optional[UUID] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    service: ReviewService = Depends(get_review_service),
    current_user: User = Depends(reviewers),
):
    filters = {}
    if decision and decision != "all":
        filters["decision"] = decision
    if exam_id is not None:
        filters["exam_id"] = exam_id
    items = service.queue(skip=skip, limit=limit, **filters)
    response.headers["X-Total-Count"] = str(service.count_queue(**filters))
    return [service.to_out(review) for review in items]


@router.get("/{review_id}", response_model=ReviewOut)
def get_review(
    review_id: UUID,
    service: ReviewService = Depends(get_review_service),
    current_user: User = Depends(reviewers),
):
    review = service.get(review_id)
    if review is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Review not found"
        )
    return service.to_out(review)


@router.post("/{review_id}/decision", response_model=ReviewOut)
def decide_review(
    review_id: UUID,
    decision_in: ReviewDecisionIn,
    service: ReviewService = Depends(get_review_service),
    current_user: User = Depends(reviewers),
):
    try:
        return service.decide(review_id, decision_in, current_user)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@router.get("/{review_id}/history", response_model=List[ReviewOut])
def review_history(
    review_id: UUID,
    service: ReviewService = Depends(get_review_service),
    current_user: User = Depends(reviewers),
):
    try:
        return service.history(review_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
