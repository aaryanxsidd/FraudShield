from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.security import ROLE_ADMIN, get_current_user, require_roles
from app.database.session import get_db
from app.models.user import User
from app.repositories.fraud_repo import FraudRepository
from app.schemas.ml import MLMetricsResponse, ModelVersionOut
from app.services.fraud_service import FraudService

router = APIRouter(prefix="/ml", tags=["Machine Learning"])

SYNTHETIC_DISCLAIMER = (
    "Evaluation metrics shown here are computed on a stratified holdout split of synthetic "
    "banking transaction data and do not represent live production financial institution performance."
)


@router.get("/models", response_model=list[ModelVersionOut])
def list_models(
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    FraudService(db).ensure_active_model()
    db.commit()
    return FraudRepository(db).list_models()


@router.get("/metrics", response_model=MLMetricsResponse)
def get_active_model_metrics(
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    svc = FraudService(db)
    active = svc.ensure_active_model()
    db.commit()
    return MLMetricsResponse(active_model=active, disclaimer=SYNTHETIC_DISCLAIMER)


@router.post("/train", response_model=MLMetricsResponse)
def retrain_ml_models(
    request: Request,
    actor: User = Depends(require_roles(ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    ip = request.client.host if request.client else "127.0.0.1"
    mv = FraudService(db).retrain_model(actor=actor, ip_address=ip)
    return MLMetricsResponse(active_model=mv, disclaimer=SYNTHETIC_DISCLAIMER)
