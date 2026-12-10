import math
import uuid
from datetime import datetime, timezone

from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload

from app.models.user import RefreshToken, Role, User


class UserRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_role_by_name(self, name: str) -> Role | None:
        return self.db.query(Role).filter(Role.name == name).first()

    def get_by_id(self, user_id: uuid.UUID) -> User | None:
        return (
            self.db.query(User)
            .options(joinedload(User.role))
            .filter(User.id == user_id)
            .first()
        )

    def get_by_email(self, email: str) -> User | None:
        return (
            self.db.query(User)
            .options(joinedload(User.role))
            .filter(func.lower(User.email) == email.lower())
            .first()
        )

    def list_users(
        self,
        *,
        search: str | None = None,
        role_name: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[User], int, int]:
        query = self.db.query(User).join(Role).options(joinedload(User.role))
        if search:
            pattern = f"%{search.strip()}%"
            query = query.filter(or_(User.email.ilike(pattern), User.full_name.ilike(pattern)))
        if role_name:
            query = query.filter(Role.name == role_name)

        total = query.count()
        total_pages = math.ceil(total / page_size) if total > 0 else 0
        items = (
            query.order_by(User.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )
        return items, total, total_pages

    def save_refresh_token(self, user_id: uuid.UUID, token_hash: str, expires_at: datetime) -> RefreshToken:
        rt = RefreshToken(user_id=user_id, token_hash=token_hash, expires_at=expires_at)
        self.db.add(rt)
        self.db.flush()
        return rt

    def get_valid_refresh_token(self, token_hash: str) -> RefreshToken | None:
        now = datetime.now(timezone.utc)
        rt = (
            self.db.query(RefreshToken)
            .filter(RefreshToken.token_hash == token_hash, RefreshToken.revoked.is_(False))
            .first()
        )
        if not rt:
            return None
        exp = rt.expires_at
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        if exp <= now:
            return None
        return rt

    def revoke_refresh_token(self, token_hash: str) -> bool:
        rt = self.db.query(RefreshToken).filter(RefreshToken.token_hash == token_hash).first()
        if rt and not rt.revoked:
            rt.revoked = True
            return True
        return False

    def revoke_all_user_tokens(self, user_id: uuid.UUID) -> int:
        updated = (
            self.db.query(RefreshToken)
            .filter(RefreshToken.user_id == user_id, RefreshToken.revoked.is_(False))
            .update({"revoked": True})
        )
        return updated
