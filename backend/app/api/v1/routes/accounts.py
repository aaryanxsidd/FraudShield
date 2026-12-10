import uuid

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.core.security import ROLE_ADMIN, ROLE_ANALYST, get_current_user, require_roles
from app.database.session import get_db
from app.models.user import User
from app.repositories.transaction_repo import TransactionRepository
from app.schemas.common import PaginatedResponse
from app.schemas.customer import AccountCreate, AccountOut, AccountUpdate
from app.schemas.transaction import TransactionListItem
from app.services.customer_service import CustomerService
from app.services.transaction_service import TransactionService

router = APIRouter(prefix="/accounts", tags=["Accounts"])


@router.post("", response_model=AccountOut, status_code=status.HTTP_201_CREATED)
def create_account(
    payload: AccountCreate,
    request: Request,
    actor: User = Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST)),
    db: Session = Depends(get_db),
):
    ip = request.client.host if request.client else "127.0.0.1"
    return CustomerService(db).create_account(payload, actor=actor, ip_address=ip)


@router.patch("/{account_id}", response_model=AccountOut)
def update_account(
    account_id: uuid.UUID,
    payload: AccountUpdate,
    request: Request,
    actor: User = Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST)),
    db: Session = Depends(get_db),
):
    ip = request.client.host if request.client else "127.0.0.1"
    return CustomerService(db).update_account(account_id, payload, actor=actor, ip_address=ip)


@router.get("/{account_id}/transactions", response_model=PaginatedResponse[TransactionListItem])
def get_account_transactions(
    account_id: uuid.UUID,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items, total, total_pages = TransactionRepository(db).list_transactions(
        account_id=account_id, page=page, page_size=page_size
    )
    return PaginatedResponse(
        items=[TransactionService.to_list_item(tx) for tx in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )
