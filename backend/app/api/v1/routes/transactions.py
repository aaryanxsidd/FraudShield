import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.core.security import ROLE_ADMIN, ROLE_ANALYST, get_current_user, require_roles
from app.database.session import get_db
from app.models.user import User
from app.repositories.transaction_repo import TransactionRepository
from app.schemas.common import PaginatedResponse
from app.schemas.transaction import (
    TransactionCreate,
    TransactionDetailOut,
    TransactionListItem,
    TransactionSimulateRequest,
)
from app.services.transaction_service import TransactionService

router = APIRouter(prefix="/transactions", tags=["Transactions"])


@router.get("", response_model=PaginatedResponse[TransactionListItem])
def list_transactions(
    search: str | None = Query(default=None),
    transaction_type: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    risk_category: str | None = Query(default=None),
    customer_id: uuid.UUID | None = Query(default=None),
    min_amount: float | None = Query(default=None, ge=0),
    max_amount: float | None = Query(default=None, ge=0),
    start_date: datetime | None = Query(default=None),
    end_date: datetime | None = Query(default=None),
    sort_by: str = Query(default="timestamp", pattern="^(timestamp|amount|risk_score|status)$"),
    sort_dir: str = Query(default="desc", pattern="^(asc|desc)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items, total, total_pages = TransactionRepository(db).list_transactions(
        search=search,
        transaction_type=transaction_type,
        status=status_filter,
        risk_category=risk_category,
        customer_id=customer_id,
        min_amount=min_amount,
        max_amount=max_amount,
        start_date=start_date,
        end_date=end_date,
        sort_by=sort_by,
        sort_dir=sort_dir,
        page=page,
        page_size=page_size,
    )
    return PaginatedResponse(
        items=[TransactionService.to_list_item(tx) for tx in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.post("", response_model=TransactionDetailOut, status_code=status.HTTP_201_CREATED)
def create_transaction(
    payload: TransactionCreate,
    request: Request,
    actor: User = Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST)),
    db: Session = Depends(get_db),
):
    ip = request.client.host if request.client else "127.0.0.1"
    return TransactionService(db).create_transaction(payload, actor=actor, ip_address=ip)


@router.post("/simulate", response_model=TransactionDetailOut, status_code=status.HTTP_201_CREATED)
def simulate_transaction(
    payload: TransactionSimulateRequest,
    request: Request,
    actor: User = Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST)),
    db: Session = Depends(get_db),
):
    ip = request.client.host if request.client else "127.0.0.1"
    return TransactionService(db).simulate_transaction(payload, actor=actor, ip_address=ip)


@router.get("/{transaction_id}", response_model=TransactionDetailOut)
def get_transaction_detail(
    transaction_id: uuid.UUID,
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return TransactionService(db).get_transaction_detail(transaction_id)
