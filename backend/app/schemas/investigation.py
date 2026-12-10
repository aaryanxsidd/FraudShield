import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class InvestigationNoteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    investigation_id: uuid.UUID
    author_id: uuid.UUID | None
    author_name: str | None = None
    note_type: str
    content: str
    created_at: datetime


class InvestigationListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    case_number: str
    transaction_id: uuid.UUID
    transaction_ref: str | None = None
    customer_id: uuid.UUID | None = None
    customer_name: str | None = None
    amount: float | None = None
    currency: str | None = None
    assigned_analyst_id: uuid.UUID | None
    assigned_analyst_name: str | None = None
    status: str
    priority: str
    risk_score: float
    opened_at: datetime
    updated_at: datetime
    resolved_at: datetime | None


class InvestigationDetailOut(BaseModel):
    case: InvestigationListItem
    resolution_summary: str | None
    notes: list[InvestigationNoteOut]


class InvestigationAssignRequest(BaseModel):
    analyst_id: uuid.UUID | None


class InvestigationStatusUpdate(BaseModel):
    status: str = Field(
        pattern="^(open|under_investigation|confirmed_fraud|false_positive|resolved)$"
    )
    resolution_summary: str | None = Field(default=None, max_length=1000)


class InvestigationNoteCreate(BaseModel):
    content: str = Field(min_length=2, max_length=2000)
    note_type: str = Field(default="comment", pattern="^(comment|evidence)$")
