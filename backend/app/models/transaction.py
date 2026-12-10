import uuid
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import DateTime, Float, ForeignKey, Index, Numeric, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Transaction(Base):
    __tablename__ = "transactions"
    __table_args__ = (
        Index("ix_transactions_customer_ts", "customer_id", "timestamp"),
        Index("ix_transactions_account_ts", "account_id", "timestamp"),
        Index("ix_transactions_type_status_ts", "transaction_type", "status", "timestamp"),
        Index("ix_transactions_timestamp_desc", "timestamp"),
        Index("ix_transactions_country", "location_country"),
        Index("ix_transactions_merchant", "merchant"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    transaction_ref: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    customer_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("customers.id", ondelete="RESTRICT"), nullable=False
    )
    account_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("accounts.id", ondelete="RESTRICT"), nullable=False
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="USD")
    transaction_type: Mapped[str] = mapped_column(String(32), nullable=False)
    merchant: Mapped[str] = mapped_column(String(150), nullable=False, default="Internal Bank")
    merchant_category: Mapped[str] = mapped_column(String(64), nullable=False, default="banking")
    location_country: Mapped[str] = mapped_column(String(64), nullable=False, default="US")
    location_city: Mapped[str] = mapped_column(String(100), nullable=False, default="New York")
    latitude: Mapped[float] = mapped_column(Float, nullable=False, default=40.7128)
    longitude: Mapped[float] = mapped_column(Float, nullable=False, default=-74.0060)
    device_info: Mapped[str] = mapped_column(String(180), nullable=False, default="Web Banking Chrome/130")
    ip_address: Mapped[str] = mapped_column(String(64), nullable=False, default="198.51.100.10")
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="completed")
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    customer: Mapped["Customer"] = relationship("Customer", back_populates="transactions")
    account: Mapped["Account"] = relationship("Account", back_populates="transactions")
    fraud_prediction: Mapped["FraudPrediction | None"] = relationship(
        "FraudPrediction", back_populates="transaction", uselist=False, cascade="all, delete-orphan"
    )
    alerts: Mapped[list["Alert"]] = relationship(
        "Alert", back_populates="transaction", cascade="all, delete-orphan"
    )
    investigation: Mapped["Investigation | None"] = relationship(
        "Investigation", back_populates="transaction", uselist=False, cascade="all, delete-orphan"
    )
