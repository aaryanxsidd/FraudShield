import math
import uuid
from datetime import datetime, timezone

from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload

from app.models.customer import Account, Customer


class CustomerRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, customer_id: uuid.UUID) -> Customer | None:
        return (
            self.db.query(Customer)
            .options(joinedload(Customer.accounts))
            .filter(Customer.id == customer_id)
            .first()
        )

    def get_by_email(self, email: str) -> Customer | None:
        return self.db.query(Customer).filter(func.lower(Customer.email) == email.lower()).first()

    def list_customers(
        self,
        *,
        search: str | None = None,
        risk_category: str | None = None,
        account_status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Customer], int, int]:
        query = self.db.query(Customer).options(joinedload(Customer.accounts))
        if search:
            pat = f"%{search.strip()}%"
            query = query.filter(
                or_(
                    Customer.full_name.ilike(pat),
                    Customer.email.ilike(pat),
                    Customer.customer_code.ilike(pat),
                    Customer.phone.ilike(pat),
                )
            )
        if risk_category:
            query = query.filter(Customer.risk_category == risk_category)
        if account_status:
            query = query.filter(Customer.account_status == account_status)

        total = query.count()
        total_pages = math.ceil(total / page_size) if total > 0 else 0
        items = (
            query.order_by(Customer.registration_date.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )
        return items, total, total_pages

    def get_account_by_id(self, account_id: uuid.UUID) -> Account | None:
        return self.db.query(Account).filter(Account.id == account_id).first()

    def next_customer_code(self) -> str:
        count = self.db.query(func.count(Customer.id)).scalar() or 0
        suffix = str(uuid.uuid4())[:4].upper()
        return f"CUST-{1001 + count}-{suffix}"

    def generate_account_number(self) -> str:
        ts_part = datetime.now(timezone.utc).strftime("%m%d%H%M")
        rand_part = str(int(uuid.uuid4().int % 10000)).zfill(4)
        return f"FS-{ts_part}-{rand_part}"
