from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.analytics.sql_analytics import SQLAnalyticsEngine
from app.core.security import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.analytics import (
    AnalyticsDistributionResponse,
    ExecutiveKPIs,
    MerchantRiskRankPoint,
    TrendPoint,
)

router = APIRouter(prefix="/analytics", tags=["Business Analytics"])


@router.get("/overview", response_model=ExecutiveKPIs)
def get_overview_kpis(
    start_date: datetime | None = Query(default=None),
    end_date: datetime | None = Query(default=None),
    transaction_type: str | None = Query(default=None),
    risk_category: str | None = Query(default=None),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return SQLAnalyticsEngine(db).get_executive_kpis(
        start_date=start_date,
        end_date=end_date,
        transaction_type=transaction_type,
        risk_category=risk_category,
    )


@router.get("/trends", response_model=list[TrendPoint])
def get_fraud_trends(
    start_date: datetime | None = Query(default=None),
    end_date: datetime | None = Query(default=None),
    transaction_type: str | None = Query(default=None),
    risk_category: str | None = Query(default=None),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return SQLAnalyticsEngine(db).get_trends(
        start_date=start_date,
        end_date=end_date,
        transaction_type=transaction_type,
        risk_category=risk_category,
    )


@router.get("/distribution", response_model=AnalyticsDistributionResponse)
def get_distributions(
    start_date: datetime | None = Query(default=None),
    end_date: datetime | None = Query(default=None),
    transaction_type: str | None = Query(default=None),
    risk_category: str | None = Query(default=None),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return SQLAnalyticsEngine(db).get_distributions(
        start_date=start_date,
        end_date=end_date,
        transaction_type=transaction_type,
        risk_category=risk_category,
    )


@router.get("/merchants", response_model=list[MerchantRiskRankPoint])
def get_merchant_ranking(
    limit: int = Query(default=12, ge=1, le=50),
    start_date: datetime | None = Query(default=None),
    end_date: datetime | None = Query(default=None),
    transaction_type: str | None = Query(default=None),
    risk_category: str | None = Query(default=None),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return SQLAnalyticsEngine(db).get_merchant_risk_ranking(
        limit=limit,
        start_date=start_date,
        end_date=end_date,
        transaction_type=transaction_type,
        risk_category=risk_category,
    )
