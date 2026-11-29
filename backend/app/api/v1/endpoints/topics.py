"""Topic endpoints."""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session
from uuid import UUID

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_roles
from app.models.user import User
from app.schemas.topic import TopicCreate, TopicOut, TopicUpdate
from app.services.topic_service import TopicService

router = APIRouter()


def get_topic_service(db: Session = Depends(get_db)) -> TopicService:
    return TopicService(db)


@router.get("", response_model=List[TopicOut])
def list_topics(
    response: Response,
    subject_id: UUID,
    parent_id: Optional[UUID] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    service: TopicService = Depends(get_topic_service),
    current_user: User = Depends(get_current_user),
):
    items = service.list_topics(
        subject_id=subject_id, parent_id=parent_id, skip=skip, limit=limit
    )
    response.headers["X-Total-Count"] = str(
        service.count_topics(subject_id, parent_id=parent_id)
    )
    return items


@router.post("", response_model=TopicOut, status_code=status.HTTP_201_CREATED)
def create_topic(
    topic_in: TopicCreate,
    service: TopicService = Depends(get_topic_service),
    current_user: User = Depends(require_roles("administrator")),
):
    try:
        return service.create(topic_in)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.get("/{topic_id}", response_model=TopicOut)
def get_topic(
    topic_id: UUID,
    service: TopicService = Depends(get_topic_service),
    current_user: User = Depends(get_current_user),
):
    topic = service.get(topic_id)
    if not topic:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Topic not found")
    return topic


@router.get("/{topic_id}/children", response_model=List[TopicOut])
def list_topic_children(
    topic_id: UUID,
    skip: int = 0,
    limit: int = 100,
    service: TopicService = Depends(get_topic_service),
    current_user: User = Depends(get_current_user),
):
    if service.get(topic_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Topic not found")
    return service.list_children(topic_id, skip=skip, limit=limit)


@router.patch("/{topic_id}", response_model=TopicOut)
def update_topic(
    topic_id: UUID,
    topic_in: TopicUpdate,
    service: TopicService = Depends(get_topic_service),
    current_user: User = Depends(require_roles("administrator")),
):
    try:
        topic = service.update(topic_id, topic_in)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    if topic is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Topic not found")
    return topic


@router.delete("/{topic_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_topic(
    topic_id: UUID,
    service: TopicService = Depends(get_topic_service),
    current_user: User = Depends(require_roles("administrator")),
):
    try:
        deleted = service.delete(topic_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Topic not found")
    return None
