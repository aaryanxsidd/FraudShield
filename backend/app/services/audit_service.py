import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.models.audit import AuditLog


class AuditService:
    @staticmethod
    def log(
        db: Session,
        *,
        action: str,
        entity_type: str,
        entity_id: str | uuid.UUID,
        user_id: uuid.UUID | None = None,
        details: dict[str, Any] | None = None,
        ip_address: str = "127.0.0.1",
        commit: bool = False,
    ) -> AuditLog:
        entry = AuditLog(
            user_id=user_id,
            action=action,
            entity_type=entity_type,
            entity_id=str(entity_id),
            details=details or {},
            ip_address=ip_address,
        )
        db.add(entry)
        if commit:
            db.commit()
            db.refresh(entry)
        else:
            db.flush()
        return entry
