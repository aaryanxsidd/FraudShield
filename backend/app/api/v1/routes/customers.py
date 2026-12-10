import uuid

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.core.security import ROLE_ADMIN, ROLE_ANALYST, get_current_user, require_roles
from app.database.session import get_db
from app.models.user import User
from app.repositories.transaction_repo import TransactionRepository
from app.schemas.common import PaginatedResponse
from app.schemas.customer import (
    CustomerCreate,
    CustomerOut,
    CustomerSummaryOut,
    CustomerUpdate,
)
from app.schemas.transaction import TransactionListItem
from app.services.customer_service import CustomerService
from app.services.transaction_service import TransactionService

router = APIRouter(prefix="/customers", tags=["Customers"])


@router.get("", response_model=PaginatedResponse[CustomerOut])
def list_customers(
    search: str | None = Query(default=None),
    risk_category: str | None = Query(default=None),
    account_status: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items, total, total_pages = CustomerService(db).list_customers(
        search=search,
        risk_category=risk_category,
        account_status=account_status,
        page=page,
        page_size=page_size,
    )
    return PaginatedResponse(
        items=items, total=total, page=page, page_size=page_size, total_pages=total_pages
    )


@router.post("", response_model=CustomerOut, status_code=status.HTTP_201_CREATED)
def create_customer(
    payload: CustomerCreate,
    request: Request,
    actor: User = Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST)),
    db: Session = Depends(get_db),
):
    ip = request.client.host if request.client else "127.0.0.1"
    return CustomerService(db).create_customer(payload, actor=actor, ip_address=ip)


@router.get("/{customer_id}", response_model=CustomerSummaryOut)
def get_customer(
    customer_id: uuid.UUID,
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return CustomerService(db).get_customer_summary(customer_id)


@router.patch("/{customer_id}", response_model=CustomerOut)
def update_customer(
    customer_id: uuid.UUID,
    payload: CustomerUpdate,
    request: Request,
    actor: User = Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST)),
    db: Session = Depends(get_db),
):
    ip = request.client.host if request.client else "127.0.0.1"
    return CustomerService(db).update_customer(customer_id, payload, actor=actor, ip_address=ip)


@router.get("/{customer_id}/transactions", response_model=PaginatedResponse[TransactionListItem])
def get_customer_transactions(
    customer_id: uuid.UUID,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items, total, total_pages = TransactionRepository(db).list_transactions(
        customer_id=customer_id, page=page, page_size=page_size
    )
    return PaginatedResponse(
        items=[TransactionService.to_list_item(tx) for tx in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )
