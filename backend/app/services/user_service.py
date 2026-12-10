import uuid

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.core.security import hash_password
from app.models.user import User
from app.repositories.user_repo import UserRepository
from app.schemas.auth import UserCreateAdmin, UserUpdateAdmin
from app.services.audit_service import AuditService
from app.services.auth_service import ensure_default_roles


class UserService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = UserRepository(db)

    def list_users(self, *, search: str | None = None, role_name: str | None = None, page: int = 1, page_size: int = 20):
        return self.repo.list_users(search=search, role_name=role_name, page=page, page_size=page_size)

    def create_user(self, payload: UserCreateAdmin, actor: User, ip_address: str = "127.0.0.1") -> User:
        if self.repo.get_by_email(payload.email):
            raise ConflictError("Email is already registered")
        roles = ensure_default_roles(self.db)
        role = roles[payload.role_name]

        user = User(
            email=payload.email.lower().strip(),
            full_name=payload.full_name.strip(),
            hashed_password=hash_password(payload.password),
            role_id=role.id,
            is_active=True,
        )
        self.db.add(user)
        self.db.flush()

        AuditService.log(
            self.db,
            action="USER_CREATED_BY_ADMIN",
            entity_type="user",
            entity_id=user.id,
            user_id=actor.id,
            details={"email": user.email, "role": role.name},
            ip_address=ip_address,
        )
        self.db.commit()
        return self.repo.get_by_id(user.id)  # type: ignore[return-value]

    def update_user(
        self,
        user_id: uuid.UUID,
        payload: UserUpdateAdmin,
        actor: User,
        ip_address: str = "127.0.0.1",
    ) -> User:
        user = self.repo.get_by_id(user_id)
        if not user:
            raise NotFoundError("User not found")

        changes: dict = {}
        if payload.full_name is not None:
            user.full_name = payload.full_name.strip()
            changes["full_name"] = user.full_name
        if payload.role_name is not None:
            roles = ensure_default_roles(self.db)
            user.role_id = roles[payload.role_name].id
            user.role = roles[payload.role_name]
            changes["role"] = payload.role_name
        if payload.is_active is not None:
            user.is_active = payload.is_active
            changes["is_active"] = payload.is_active
            if not payload.is_active:
                self.repo.revoke_all_user_tokens(user.id)

        AuditService.log(
            self.db,
            action="USER_UPDATED_BY_ADMIN",
            entity_type="user",
            entity_id=user.id,
            user_id=actor.id,
            details=changes,
            ip_address=ip_address,
        )
        self.db.commit()
        return self.repo.get_by_id(user.id)  # type: ignore[return-value]
