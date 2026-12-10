import uuid
from decimal import Decimal

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models.customer import Account, Customer
from app.models.fraud import FraudPrediction
from app.models.transaction import Transaction
from app.models.user import User
from app.repositories.customer_repo import CustomerRepository
from app.schemas.customer import (
    AccountCreate,
    AccountUpdate,
    CustomerCreate,
    CustomerSummaryOut,
    CustomerUpdate,
)
from app.services.audit_service import AuditService


class CustomerService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = CustomerRepository(db)

    def list_customers(
        self,
        *,
        search: str | None = None,
        risk_category: str | None = None,
        account_status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ):
        return self.repo.list_customers(
            search=search,
            risk_category=risk_category,
            account_status=account_status,
            page=page,
            page_size=page_size,
        )

    def get_customer_summary(self, customer_id: uuid.UUID) -> CustomerSummaryOut:
        customer = self.repo.get_by_id(customer_id)
        if not customer:
            raise NotFoundError("Customer not found")

        total_balance = sum((acc.current_balance for acc in customer.accounts), Decimal("0.00"))
        total_tx = (
            self.db.query(func.count(Transaction.id))
            .filter(Transaction.customer_id == customer_id)
            .scalar()
            or 0
        )
        flagged_tx = (
            self.db.query(func.count(Transaction.id))
            .join(FraudPrediction, Transaction.id == FraudPrediction.transaction_id)
            .filter(
                Transaction.customer_id == customer_id,
                FraudPrediction.risk_category.in_(["high", "critical"]),
            )
            .scalar()
            or 0
        )
        avg_amt = (
            self.db.query(func.avg(Transaction.amount))
            .filter(Transaction.customer_id == customer_id)
            .scalar()
        )
        return CustomerSummaryOut(
            customer=customer,
            total_balance=total_balance,
            total_transactions=int(total_tx),
            flagged_transactions=int(flagged_tx),
            avg_transaction_amount=round(float(avg_amt or 0.0), 2),
        )

    def create_customer(
        self, payload: CustomerCreate, actor: User, ip_address: str = "127.0.0.1"
    ) -> Customer:
        if self.repo.get_by_email(payload.email):
            raise ConflictError("Customer with this email already exists")

        customer = Customer(
            customer_code=self.repo.next_customer_code(),
            full_name=payload.full_name.strip(),
            email=payload.email.lower().strip(),
            phone=payload.phone.strip(),
            address=payload.address.strip(),
            risk_category=payload.risk_category,
            account_status=payload.account_status,
        )
        self.db.add(customer)
        self.db.flush()

        AuditService.log(
            self.db,
            action="CUSTOMER_CREATED",
            entity_type="customer",
            entity_id=customer.id,
            user_id=actor.id,
            details={"customer_code": customer.customer_code, "email": customer.email},
            ip_address=ip_address,
        )
        self.db.commit()
        return self.repo.get_by_id(customer.id)  # type: ignore[return-value]

    def update_customer(
        self,
        customer_id: uuid.UUID,
        payload: CustomerUpdate,
        actor: User,
        ip_address: str = "127.0.0.1",
    ) -> Customer:
        customer = self.repo.get_by_id(customer_id)
        if not customer:
            raise NotFoundError("Customer not found")

        changes: dict = {}
        for field in ("full_name", "phone", "address", "risk_category", "account_status"):
            val = getattr(payload, field)
            if val is not None:
                setattr(customer, field, val.strip() if isinstance(val, str) else val)
                changes[field] = val
        if payload.email is not None and payload.email.lower() != customer.email.lower():
            if self.repo.get_by_email(payload.email):
                raise ConflictError("Another customer already uses this email")
            customer.email = payload.email.lower().strip()
            changes["email"] = customer.email

        AuditService.log(
            self.db,
            action="CUSTOMER_UPDATED",
            entity_type="customer",
            entity_id=customer.id,
            user_id=actor.id,
            details=changes,
            ip_address=ip_address,
        )
        self.db.commit()
        return self.repo.get_by_id(customer.id)  # type: ignore[return-value]

    def create_account(
        self, payload: AccountCreate, actor: User, ip_address: str = "127.0.0.1"
    ) -> Account:
        customer = self.repo.get_by_id(payload.customer_id)
        if not customer:
            raise NotFoundError("Customer not found")

        account = Account(
            customer_id=customer.id,
            account_number=self.repo.generate_account_number(),
            account_type=payload.account_type,
            current_balance=payload.initial_balance,
            currency=payload.currency.upper(),
            status="active",
        )
        self.db.add(account)
        self.db.flush()

        AuditService.log(
            self.db,
            action="ACCOUNT_OPENED",
            entity_type="account",
            entity_id=account.id,
            user_id=actor.id,
            details={
                "customer_id": str(customer.id),
                "account_number": account.account_number,
                "account_type": account.account_type,
                "initial_balance": str(account.current_balance),
            },
            ip_address=ip_address,
        )
        self.db.commit()
        self.db.refresh(account)
        return account

    def update_account(
        self,
        account_id: uuid.UUID,
        payload: AccountUpdate,
        actor: User,
        ip_address: str = "127.0.0.1",
    ) -> Account:
        account = self.repo.get_account_by_id(account_id)
        if not account:
            raise NotFoundError("Account not found")

        prev_status = account.status
        account.status = payload.status
        AuditService.log(
            self.db,
            action="ACCOUNT_STATUS_UPDATED",
            entity_type="account",
            entity_id=account.id,
            user_id=actor.id,
            details={"from": prev_status, "to": payload.status, "account_number": account.account_number},
            ip_address=ip_address,
        )
        self.db.commit()
        self.db.refresh(account)
        return account
