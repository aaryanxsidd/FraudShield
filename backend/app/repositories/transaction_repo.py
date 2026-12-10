import math
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import asc, desc, func, or_
from sqlalchemy.orm import Session, joinedload

from app.models.customer import Customer
from app.models.fraud import FraudPrediction
from app.models.investigation import Investigation
from app.models.transaction import Transaction


class TransactionRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, tx_id: uuid.UUID) -> Transaction | None:
        return (
            self.db.query(Transaction)
            .options(
                joinedload(Transaction.customer),
                joinedload(Transaction.account),
                joinedload(Transaction.fraud_prediction).joinedload(FraudPrediction.model_version),
                joinedload(Transaction.investigation),
            )
            .filter(Transaction.id == tx_id)
            .first()
        )

    def list_transactions(
        self,
        *,
        search: str | None = None,
        transaction_type: str | None = None,
        status: str | None = None,
        risk_category: str | None = None,
        customer_id: uuid.UUID | None = None,
        account_id: uuid.UUID | None = None,
        min_amount: float | None = None,
        max_amount: float | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        sort_by: str = "timestamp",
        sort_dir: str = "desc",
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Transaction], int, int]:
        query = (
            self.db.query(Transaction)
            .outerjoin(FraudPrediction, Transaction.id == FraudPrediction.transaction_id)
            .join(Customer, Transaction.customer_id == Customer.id)
            .options(
                joinedload(Transaction.customer),
                joinedload(Transaction.account),
                joinedload(Transaction.fraud_prediction),
            )
        )

        if search:
            pat = f"%{search.strip()}%"
            query = query.filter(
                or_(
                    Transaction.transaction_ref.ilike(pat),
                    Transaction.merchant.ilike(pat),
                    Transaction.location_city.ilike(pat),
                    Transaction.ip_address.ilike(pat),
                    Customer.full_name.ilike(pat),
                )
            )
        if transaction_type:
            query = query.filter(Transaction.transaction_type == transaction_type)
        if status:
            query = query.filter(Transaction.status == status)
        if risk_category:
            query = query.filter(FraudPrediction.risk_category == risk_category)
        if customer_id:
            query = query.filter(Transaction.customer_id == customer_id)
        if account_id:
            query = query.filter(Transaction.account_id == account_id)
        if min_amount is not None:
            query = query.filter(Transaction.amount >= min_amount)
        if max_amount is not None:
            query = query.filter(Transaction.amount <= max_amount)
        if start_date is not None:
            query = query.filter(Transaction.timestamp >= start_date)
        if end_date is not None:
            query = query.filter(Transaction.timestamp <= end_date)

        total = query.count()
        total_pages = math.ceil(total / page_size) if total > 0 else 0

        sort_map = {
            "timestamp": Transaction.timestamp,
            "amount": Transaction.amount,
            "risk_score": FraudPrediction.risk_score,
            "status": Transaction.status,
        }
        order_col = sort_map.get(sort_by, Transaction.timestamp)
        order_expr = desc(order_col) if sort_dir.lower() == "desc" else asc(order_col)

        items = (
            query.order_by(order_expr, Transaction.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )
        return items, total, total_pages

    def get_customer_behavioral_context(self, customer_id: uuid.UUID, ref_time: datetime) -> dict:
        """Compute historical behavioral context from DB for online feature engineering."""
        avg_amt = (
            self.db.query(func.avg(Transaction.amount))
            .filter(Transaction.customer_id == customer_id)
            .scalar()
        )
        one_hour_ago = ref_time - timedelta(hours=1)
        one_day_ago = ref_time - timedelta(hours=24)

        tx_count_1h = (
            self.db.query(func.count(Transaction.id))
            .filter(Transaction.customer_id == customer_id, Transaction.timestamp >= one_hour_ago)
            .scalar()
            or 0
        )
        tx_count_24h = (
            self.db.query(func.count(Transaction.id))
            .filter(Transaction.customer_id == customer_id, Transaction.timestamp >= one_day_ago)
            .scalar()
            or 0
        )
        failed_24h = (
            self.db.query(func.count(Transaction.id))
            .filter(
                Transaction.customer_id == customer_id,
                Transaction.timestamp >= one_day_ago,
                Transaction.status == "failed",
            )
            .scalar()
            or 0
        )
        last_tx = (
            self.db.query(Transaction)
            .filter(Transaction.customer_id == customer_id)
            .order_by(Transaction.timestamp.desc())
            .first()
        )
        known_devices = {
            row[0]
            for row in self.db.query(Transaction.device_info)
            .filter(Transaction.customer_id == customer_id)
            .distinct()
            .all()
        }
        home_country_row = (
            self.db.query(Transaction.location_country, func.count(Transaction.id).label("cnt"))
            .filter(Transaction.customer_id == customer_id)
            .group_by(Transaction.location_country)
            .order_by(desc("cnt"))
            .first()
        )

        return {
            "avg_amount": float(avg_amt) if avg_amt is not None else 220.0,
            "tx_count_1h": int(tx_count_1h),
            "tx_count_24h": int(tx_count_24h),
            "failed_tx_count_24h": int(failed_24h),
            "last_tx": last_tx,
            "known_devices": known_devices,
            "home_country": home_country_row[0] if home_country_row else "US",
        }
