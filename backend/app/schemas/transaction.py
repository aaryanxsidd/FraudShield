import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class DetectionReason(BaseModel):
    code: str
    source: str  # "rule" | "ml_supervised" | "ml_anomaly" | "baseline"
    severity: str  # "low" | "medium" | "high" | "critical"
    description: str
    contribution: float


class FraudPredictionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    transaction_id: uuid.UUID
    model_version_id: uuid.UUID | None
    model_version_label: str | None = None
    fraud_probability: float
    anomaly_score: float
    rule_score: float
    risk_score: float
    risk_category: str
    detection_reasons: list[dict]
    feature_snapshot: dict
    predicted_at: datetime


class TransactionCreate(BaseModel):
    customer_id: uuid.UUID
    account_id: uuid.UUID
    amount: Decimal = Field(gt=Decimal("0.00"), le=Decimal("10000000.00"))
    currency: str = Field(default="USD", min_length=3, max_length=8)
    transaction_type: str = Field(pattern="^(deposit|withdrawal|bank_transfer|card_payment)$")
    merchant: str = Field(min_length=2, max_length=150)
    merchant_category: str = Field(default="retail", min_length=2, max_length=64)
    location_country: str = Field(default="US", min_length=2, max_length=64)
    location_city: str = Field(default="New York", min_length=2, max_length=100)
    latitude: float = Field(default=40.7128, ge=-90.0, le=90.0)
    longitude: float = Field(default=-74.0060, ge=-180.0, le=180.0)
    device_info: str = Field(default="Web Banking Chrome/130", min_length=2, max_length=180)
    ip_address: str = Field(default="198.51.100.42", min_length=7, max_length=64)
    simulate_failure: bool = False


class TransactionSimulateRequest(BaseModel):
    profile: str = Field(default="random", pattern="^(random|legitimate|suspicious)$")
    customer_id: uuid.UUID | None = None


class TransactionListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    transaction_ref: str
    customer_id: uuid.UUID
    customer_name: str | None = None
    account_id: uuid.UUID
    account_number: str | None = None
    amount: Decimal
    currency: str
    transaction_type: str
    merchant: str
    merchant_category: str
    location_country: str
    location_city: str
    device_info: str
    ip_address: str
    status: str
    timestamp: datetime
    risk_score: float | None = None
    risk_category: str | None = None
    fraud_probability: float | None = None


class TransactionDetailOut(BaseModel):
    transaction: TransactionListItem
    latitude: float
    longitude: float
    fraud_prediction: FraudPredictionOut | None = None
    investigation_id: uuid.UUID | None = None
    investigation_case_number: str | None = None
    investigation_status: str | None = None
