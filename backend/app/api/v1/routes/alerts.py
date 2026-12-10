import uuid

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.core.security import ROLE_ADMIN, ROLE_ANALYST, get_current_user, require_roles
from app.database.session import get_db
from app.models.user import User
from app.repositories.fraud_repo import FraudRepository
from app.schemas.common import PaginatedResponse
from app.schemas.fraud import AlertOut, AlertUpdate
from app.services.fraud_service import FraudService

router = APIRouter(prefix="/alerts", tags=["Alerts"])


@router.get("", response_model=PaginatedResponse[AlertOut])
def list_alerts(
    status_filter: str | None = Query(default=None, alias="status"),
    severity: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items, total, total_pages = FraudRepository(db).list_alerts(
        status=status_filter, severity=severity, page=page, page_size=page_size
    )
    out = [
        AlertOut(
            id=a.id,
            transaction_id=a.transaction_id,
            transaction_ref=a.transaction.transaction_ref if a.transaction else None,
            fraud_prediction_id=a.fraud_prediction_id,
            severity=a.severity,
            status=a.status,
            title=a.title,
            description=a.description,
            risk_score=a.fraud_prediction.risk_score if a.fraud_prediction else None,
            created_at=a.created_at,
            acknowledged_at=a.acknowledged_at,
        )
        for a in items
    ]
    return PaginatedResponse(
        items=out, total=total, page=page, page_size=page_size, total_pages=total_pages
    )


@router.patch("/{alert_id}", response_model=AlertOut)
def update_alert(
    alert_id: uuid.UUID,
    payload: AlertUpdate,
    request: Request,
    actor: User = Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST)),
    db: Session = Depends(get_db),
):
    ip = request.client.host if request.client else "127.0.0.1"
    a = FraudService(db).update_alert(alert_id, payload, actor=actor, ip_address=ip)
    return AlertOut(
        id=a.id,
        transaction_id=a.transaction_id,
        transaction_ref=a.transaction.transaction_ref if a.transaction else None,
        fraud_prediction_id=a.fraud_prediction_id,
        severity=a.severity,
        status=a.status,
        title=a.title,
        description=a.description,
        risk_score=a.fraud_prediction.risk_score if a.fraud_prediction else None,
        created_at=a.created_at,
        acknowledged_at=a.acknowledged_at,
    )
