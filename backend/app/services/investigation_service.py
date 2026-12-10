import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.exceptions import DomainError, NotFoundError
from app.models.investigation import Investigation, InvestigationNote
from app.models.user import User
from app.repositories.fraud_repo import InvestigationRepository
from app.repositories.user_repo import UserRepository
from app.schemas.investigation import (
    InvestigationAssignRequest,
    InvestigationDetailOut,
    InvestigationListItem,
    InvestigationNoteCreate,
    InvestigationNoteOut,
    InvestigationStatusUpdate,
)
from app.services.audit_service import AuditService
from app.services.stream_service import stream_service

VALID_STATUS_TRANSITIONS: dict[str, set[str]] = {
    "open": {"under_investigation", "confirmed_fraud", "false_positive", "resolved"},
    "under_investigation": {"open", "confirmed_fraud", "false_positive", "resolved"},
    "confirmed_fraud": {"resolved", "under_investigation"},
    "false_positive": {"resolved", "under_investigation"},
    "resolved": {"under_investigation"},
}


class InvestigationService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = InvestigationRepository(db)
        self.user_repo = UserRepository(db)

    def list_investigations(
        self,
        *,
        status: str | None = None,
        priority: str | None = None,
        analyst_id: uuid.UUID | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[InvestigationListItem], int, int]:
        items, total, total_pages = self.repo.list_investigations(
            status=status, priority=priority, analyst_id=analyst_id, page=page, page_size=page_size
        )
        return [self.to_list_item(inv) for inv in items], total, total_pages

    def get_detail(self, inv_id: uuid.UUID) -> InvestigationDetailOut:
        inv = self.repo.get_by_id(inv_id)
        if not inv:
            raise NotFoundError("Investigation case not found")
        return self._to_detail(inv)

    def assign_analyst(
        self,
        inv_id: uuid.UUID,
        payload: InvestigationAssignRequest,
        actor: User,
        ip_address: str = "127.0.0.1",
    ) -> InvestigationDetailOut:
        inv = self.repo.get_by_id(inv_id)
        if not inv:
            raise NotFoundError("Investigation case not found")

        analyst_name = "Unassigned"
        if payload.analyst_id is not None:
            analyst = self.user_repo.get_by_id(payload.analyst_id)
            if not analyst:
                raise NotFoundError("Target analyst not found")
            if analyst.role.name not in ("admin", "fraud_analyst"):
                raise DomainError("Cases can only be assigned to Fraud Analysts or Administrators")
            inv.assigned_analyst_id = analyst.id
            analyst_name = analyst.full_name
            if inv.status == "open":
                inv.status = "under_investigation"
        else:
            inv.assigned_analyst_id = None

        note = InvestigationNote(
            investigation_id=inv.id,
            author_id=actor.id,
            note_type="assignment",
            content=f"Case assigned to {analyst_name} by {actor.full_name}.",
        )
        self.db.add(note)
        AuditService.log(
            self.db,
            action="INVESTIGATION_ASSIGNED",
            entity_type="investigation",
            entity_id=inv.id,
            user_id=actor.id,
            details={"case_number": inv.case_number, "assigned_to": analyst_name},
            ip_address=ip_address,
        )
        self.db.commit()

        stream_service.publish_sync(
            "investigation_updated",
            {"investigation_id": str(inv.id), "case_number": inv.case_number, "status": inv.status, "assigned_to": analyst_name},
        )
        return self.get_detail(inv.id)

    def update_status(
        self,
        inv_id: uuid.UUID,
        payload: InvestigationStatusUpdate,
        actor: User,
        ip_address: str = "127.0.0.1",
    ) -> InvestigationDetailOut:
        inv = self.repo.get_by_id(inv_id)
        if not inv:
            raise NotFoundError("Investigation case not found")

        prev = inv.status
        if payload.status != prev and payload.status not in VALID_STATUS_TRANSITIONS.get(prev, set()):
            raise DomainError(f"Invalid case transition from '{prev}' to '{payload.status}'")

        inv.status = payload.status
        if payload.resolution_summary is not None:
            inv.resolution_summary = payload.resolution_summary.strip()

        if payload.status in ("confirmed_fraud", "false_positive", "resolved"):
            inv.resolved_at = datetime.now(timezone.utc)
            if inv.transaction:
                if payload.status == "confirmed_fraud":
                    inv.transaction.status = "blocked"
                elif payload.status == "false_positive":
                    inv.transaction.status = "completed"
        else:
            inv.resolved_at = None

        note = InvestigationNote(
            investigation_id=inv.id,
            author_id=actor.id,
            note_type="status_change",
            content=(
                f"Status changed from '{prev}' to '{payload.status}'."
                + (f" Summary: {payload.resolution_summary.strip()}" if payload.resolution_summary else "")
            ),
        )
        self.db.add(note)
        AuditService.log(
            self.db,
            action="INVESTIGATION_STATUS_CHANGED",
            entity_type="investigation",
            entity_id=inv.id,
            user_id=actor.id,
            details={"case_number": inv.case_number, "from": prev, "to": payload.status},
            ip_address=ip_address,
        )
        self.db.commit()

        stream_service.publish_sync(
            "investigation_updated",
            {"investigation_id": str(inv.id), "case_number": inv.case_number, "status": inv.status},
        )
        return self.get_detail(inv.id)

    def add_note(
        self,
        inv_id: uuid.UUID,
        payload: InvestigationNoteCreate,
        actor: User,
        ip_address: str = "127.0.0.1",
    ) -> InvestigationNoteOut:
        inv = self.repo.get_by_id(inv_id)
        if not inv:
            raise NotFoundError("Investigation case not found")

        note = InvestigationNote(
            investigation_id=inv.id,
            author_id=actor.id,
            note_type=payload.note_type,
            content=payload.content.strip(),
        )
        self.db.add(note)
        self.db.flush()

        AuditService.log(
            self.db,
            action="INVESTIGATION_NOTE_ADDED",
            entity_type="investigation",
            entity_id=inv.id,
            user_id=actor.id,
            details={"case_number": inv.case_number, "note_type": note.note_type},
            ip_address=ip_address,
        )
        self.db.commit()
        return InvestigationNoteOut(
            id=note.id,
            investigation_id=note.investigation_id,
            author_id=note.author_id,
            author_name=actor.full_name,
            note_type=note.note_type,
            content=note.content,
            created_at=note.created_at,
        )

    @staticmethod
    def to_list_item(inv: Investigation) -> InvestigationListItem:
        tx = inv.transaction
        cust = tx.customer if tx else None
        return InvestigationListItem(
            id=inv.id,
            case_number=inv.case_number,
            transaction_id=inv.transaction_id,
            transaction_ref=tx.transaction_ref if tx else None,
            customer_id=tx.customer_id if tx else None,
            customer_name=cust.full_name if cust else None,
            amount=float(tx.amount) if tx else None,
            currency=tx.currency if tx else None,
            assigned_analyst_id=inv.assigned_analyst_id,
            assigned_analyst_name=inv.assigned_analyst.full_name if inv.assigned_analyst else None,
            status=inv.status,
            priority=inv.priority,
            risk_score=inv.risk_score,
            opened_at=inv.opened_at,
            updated_at=inv.updated_at,
            resolved_at=inv.resolved_at,
        )

    def _to_detail(self, inv: Investigation) -> InvestigationDetailOut:
        notes = [
            InvestigationNoteOut(
                id=n.id,
                investigation_id=n.investigation_id,
                author_id=n.author_id,
                author_name=n.author.full_name if n.author else "FraudShield System",
                note_type=n.note_type,
                content=n.content,
                created_at=n.created_at,
            )
            for n in inv.notes
        ]
        return InvestigationDetailOut(
            case=self.to_list_item(inv),
            resolution_summary=inv.resolution_summary,
            notes=notes,
        )
