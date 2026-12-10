import math
import uuid

from sqlalchemy import desc
from sqlalchemy.orm import Session, joinedload

from app.models.fraud import Alert, FraudPrediction, FraudRule, ModelVersion
from app.models.investigation import Investigation, InvestigationNote
from app.models.transaction import Transaction


class FraudRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_active_model(self) -> ModelVersion | None:
        return (
            self.db.query(ModelVersion)
            .filter(ModelVersion.is_active.is_(True))
            .order_by(ModelVersion.trained_at.desc())
            .first()
        )

    def list_models(self) -> list[ModelVersion]:
        return self.db.query(ModelVersion).order_by(ModelVersion.trained_at.desc()).all()

    def list_rules(self) -> list[FraudRule]:
        return self.db.query(FraudRule).order_by(FraudRule.rule_key.asc()).all()

    def get_rule_by_id(self, rule_id: uuid.UUID) -> FraudRule | None:
        return self.db.query(FraudRule).filter(FraudRule.id == rule_id).first()

    def list_alerts(
        self,
        *,
        status: str | None = None,
        severity: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Alert], int, int]:
        query = (
            self.db.query(Alert)
            .options(
                joinedload(Alert.transaction),
                joinedload(Alert.fraud_prediction),
            )
        )
        if status:
            query = query.filter(Alert.status == status)
        if severity:
            query = query.filter(Alert.severity == severity)

        total = query.count()
        total_pages = math.ceil(total / page_size) if total > 0 else 0
        items = (
            query.order_by(Alert.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )
        return items, total, total_pages

    def get_alert_by_id(self, alert_id: uuid.UUID) -> Alert | None:
        return (
            self.db.query(Alert)
            .options(joinedload(Alert.transaction), joinedload(Alert.fraud_prediction))
            .filter(Alert.id == alert_id)
            .first()
        )


class InvestigationRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, inv_id: uuid.UUID) -> Investigation | None:
        return (
            self.db.query(Investigation)
            .options(
                joinedload(Investigation.transaction).joinedload(Transaction.customer),
                joinedload(Investigation.assigned_analyst),
                joinedload(Investigation.notes).joinedload(InvestigationNote.author),
            )
            .filter(Investigation.id == inv_id)
            .first()
        )

    def list_investigations(
        self,
        *,
        status: str | None = None,
        priority: str | None = None,
        analyst_id: uuid.UUID | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Investigation], int, int]:
        query = (
            self.db.query(Investigation)
            .options(
                joinedload(Investigation.transaction).joinedload(Transaction.customer),
                joinedload(Investigation.assigned_analyst),
            )
        )
        if status:
            query = query.filter(Investigation.status == status)
        if priority:
            query = query.filter(Investigation.priority == priority)
        if analyst_id:
            query = query.filter(Investigation.assigned_analyst_id == analyst_id)

        total = query.count()
        total_pages = math.ceil(total / page_size) if total > 0 else 0
        items = (
            query.order_by(desc(Investigation.risk_score), Investigation.opened_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )
        return items, total, total_pages
