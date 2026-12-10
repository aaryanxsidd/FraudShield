import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class AccountBase(BaseModel):
    account_type: str = Field(pattern="^(checking|savings|credit|business)$")
    currency: str = Field(default="USD", min_length=3, max_length=8)


class AccountCreate(AccountBase):
    customer_id: uuid.UUID
    initial_balance: Decimal = Field(default=Decimal("0.00"), ge=Decimal("0.00"))


class AccountUpdate(BaseModel):
    status: str = Field(pattern="^(active|frozen|closed)$")


class AccountOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    customer_id: uuid.UUID
    account_number: str
    account_type: str
    current_balance: Decimal
    currency: str
    status: str
    created_at: datetime
    updated_at: datetime


class CustomerCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    phone: str = Field(min_length=5, max_length=40)
    address: str = Field(min_length=5, max_length=500)
    risk_category: str = Field(default="low", pattern="^(low|medium|high|critical)$")
    account_status: str = Field(default="active", pattern="^(active|suspended|closed)$")


class CustomerUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, min_length=5, max_length=40)
    address: str | None = Field(default=None, min_length=5, max_length=500)
    risk_category: str | None = Field(default=None, pattern="^(low|medium|high|critical)$")
    account_status: str | None = Field(default=None, pattern="^(active|suspended|closed)$")


class CustomerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    customer_code: str
    full_name: str
    email: EmailStr
    phone: str
    address: str
    risk_category: str
    account_status: str
    registration_date: datetime
    updated_at: datetime
    accounts: list[AccountOut] = []


class CustomerSummaryOut(BaseModel):
    customer: CustomerOut
    total_balance: Decimal
    total_transactions: int
    flagged_transactions: int
    avg_transaction_amount: float
