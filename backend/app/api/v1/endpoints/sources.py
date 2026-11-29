"""Source repository endpoints."""
from typing import List, Optional
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Response,
    UploadFile,
    status,
)
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_roles
from app.models.user import User
from app.schemas.source import (
    SourceChunkOut,
    SourceCreate,
    SourceDocumentOut,
    SourceOut,
    SourceUpdate,
    SourceVersionOut,
)
from app.services.source_service import SourceService

router = APIRouter()

staff = require_roles("administrator", "question_reviewer")


def get_source_service(db: Session = Depends(get_db)) -> SourceService:
    return SourceService(db)


@router.get("", response_model=List[SourceOut])
def list_sources(
    response: Response,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    service: SourceService = Depends(get_source_service),
    current_user: User = Depends(get_current_user),
):
    items = service.list_sources(skip=skip, limit=limit)
    response.headers["X-Total-Count"] = str(service.count_sources())
    return items


@router.post("", response_model=SourceOut, status_code=status.HTTP_201_CREATED)
def create_source(
    source_in: SourceCreate,
    service: SourceService = Depends(get_source_service),
    current_user: User = Depends(require_roles("administrator")),
):
    try:
        return service.create(source_in)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@router.get("/{source_id}", response_model=SourceOut)
def get_source(
    source_id: UUID,
    service: SourceService = Depends(get_source_service),
    current_user: User = Depends(get_current_user),
):
    source = service.sources.get(source_id)
    if source is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Source not found"
        )
    return source


@router.patch("/{source_id}", response_model=SourceOut)
def update_source(
    source_id: UUID,
    source_in: SourceUpdate,
    service: SourceService = Depends(get_source_service),
    current_user: User = Depends(require_roles("administrator")),
):
    try:
        return service.update(source_id, source_in)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@router.delete("/{source_id}", status_code=status.HTTP_204_NO_CONTENT)
def retire_source(
    source_id: UUID,
    service: SourceService = Depends(get_source_service),
    current_user: User = Depends(require_roles("administrator")),
):
    if not service.retire(source_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Source not found"
        )


@router.post(
    "/{source_id}/versions",
    response_model=SourceVersionOut,
    status_code=status.HTTP_201_CREATED,
)
def add_source_version(
    source_id: UUID,
    version_label: str = Form(...),
    notes: Optional[str] = Form(None),
    service: SourceService = Depends(get_source_service),
    current_user: User = Depends(require_roles("administrator")),
):
    try:
        return service.add_version(source_id, version_label, notes)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.get("/{source_id}/versions", response_model=List[SourceVersionOut])
def list_source_versions(
    response: Response,
    source_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    service: SourceService = Depends(get_source_service),
    current_user: User = Depends(staff),
):
    try:
        items = service.list_versions(source_id, skip=skip, limit=limit)
        total = service.count_versions(source_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    response.headers["X-Total-Count"] = str(total)
    return items


@router.post(
    "/{source_id}/documents",
    response_model=SourceDocumentOut,
    status_code=status.HTTP_201_CREATED,
)
def upload_source_document(
    source_id: UUID,
    file: UploadFile = File(...),
    version_label: Optional[str] = Form(None),
    notes: Optional[str] = Form(None),
    service: SourceService = Depends(get_source_service),
    current_user: User = Depends(require_roles("administrator")),
):
    try:
        return service.upload_document(
            source_id, file, version_label=version_label, notes=notes
        )
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@router.get("/{source_id}/chunks", response_model=List[SourceChunkOut])
def list_source_chunks(
    response: Response,
    source_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    service: SourceService = Depends(get_source_service),
    current_user: User = Depends(staff),
):
    try:
        items = service.list_chunks(source_id, skip=skip, limit=limit)
        total = service.count_chunks(source_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    response.headers["X-Total-Count"] = str(total)
    return items
