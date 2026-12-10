import uuid

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.core.security import ROLE_ADMIN, ROLE_ANALYST, get_current_user, require_roles
from app.database.session import get_db
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.investigation import (
    InvestigationAssignRequest,
    InvestigationDetailOut,
    InvestigationListItem,
    InvestigationNoteCreate,
    InvestigationNoteOut,
    InvestigationStatusUpdate,
)
from app.services.investigation_service import InvestigationService

router = APIRouter(prefix="/investigations", tags=["Investigations"])


@router.get("", response_model=PaginatedResponse[InvestigationListItem])
def list_investigations(
    status_filter: str | None = Query(default=None, alias="status"),
    priority: str | None = Query(default=None),
    analyst_id: uuid.UUID | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items, total, total_pages = InvestigationService(db).list_investigations(
        status=status_filter,
        priority=priority,
        analyst_id=analyst_id,
        page=page,
        page_size=page_size,
    )
    return PaginatedResponse(
        items=items, total=total, page=page, page_size=page_size, total_pages=total_pages
    )


@router.get("/{investigation_id}", response_model=InvestigationDetailOut)
def get_investigation(
    investigation_id: uuid.UUID,
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return InvestigationService(db).get_detail(investigation_id)


@router.patch("/{investigation_id}/assign", response_model=InvestigationDetailOut)
def assign_investigation(
    investigation_id: uuid.UUID,
    payload: InvestigationAssignRequest,
    request: Request,
    actor: User = Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST)),
    db: Session = Depends(get_db),
):
    ip = request.client.host if request.client else "127.0.0.1"
    return InvestigationService(db).assign_analyst(
        investigation_id, payload, actor=actor, ip_address=ip
    )


@router.patch("/{investigation_id}/status", response_model=InvestigationDetailOut)
def update_investigation_status(
    investigation_id: uuid.UUID,
    payload: InvestigationStatusUpdate,
    request: Request,
    actor: User = Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST)),
    db: Session = Depends(get_db),
):
    ip = request.client.host if request.client else "127.0.0.1"
    return InvestigationService(db).update_status(
        investigation_id, payload, actor=actor, ip_address=ip
    )


@router.post(
    "/{investigation_id}/notes",
    response_model=InvestigationNoteOut,
    status_code=status.HTTP_201_CREATED,
)
def add_investigation_note(
    investigation_id: uuid.UUID,
    payload: InvestigationNoteCreate,
    request: Request,
    actor: User = Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST)),
    db: Session = Depends(get_db),
):
    ip = request.client.host if request.client else "127.0.0.1"
    return InvestigationService(db).add_note(
        investigation_id, payload, actor=actor, ip_address=ip
    )
