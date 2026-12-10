import uuid

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.security import ROLE_ADMIN, get_current_user, require_roles
from app.database.session import get_db
from app.models.user import User
from app.schemas.fraud import FraudRuleOut, FraudRuleUpdate
from app.services.fraud_service import FraudService

router = APIRouter(prefix="/fraud", tags=["Fraud Rules"])


@router.get("/rules", response_model=list[FraudRuleOut])
def list_fraud_rules(
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return FraudService(db).list_rules()


@router.patch("/rules/{rule_id}", response_model=FraudRuleOut)
def update_fraud_rule(
    rule_id: uuid.UUID,
    payload: FraudRuleUpdate,
    request: Request,
    actor: User = Depends(require_roles(ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    ip = request.client.host if request.client else "127.0.0.1"
    return FraudService(db).update_rule(rule_id, payload, actor=actor, ip_address=ip)
