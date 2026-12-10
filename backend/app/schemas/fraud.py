import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class FraudRuleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    rule_key: str
    name: str
    description: str
    is_enabled: bool
    threshold_value: float
    weight: float
    config: dict
    updated_at: datetime


class FraudRuleUpdate(BaseModel):
    is_enabled: bool | None = None
    threshold_value: float | None = Field(default=None, gt=0)
    weight: float | None = Field(default=None, ge=0, le=100)


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    transaction_id: uuid.UUID
    transaction_ref: str | None = None
    fraud_prediction_id: uuid.UUID | None
    severity: str
    status: str
    title: str
    description: str
    risk_score: float | None = None
    created_at: datetime
    acknowledged_at: datetime | None


class AlertUpdate(BaseModel):
    status: str = Field(pattern="^(acknowledged|dismissed|escalated)$")
