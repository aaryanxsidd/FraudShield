from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError, UnauthorizedError
from app.core.security import (
    ROLE_PERMISSIONS,
    ROLE_VIEWER,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.models.user import Role, User
from app.repositories.user_repo import UserRepository
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.services.audit_service import AuditService


def ensure_default_roles(db: Session) -> dict[str, Role]:
    descriptions = {
        "admin": "Full platform administration, rule configuration, ML retraining, and user management.",
        "fraud_analyst": "Investigate alerts, manage cases, create/simulate transactions, and update customers.",
        "viewer": "Read-only executive dashboard, analytics, and transaction monitoring access.",
    }
    roles: dict[str, Role] = {}
    for name, perms in ROLE_PERMISSIONS.items():
        role = db.query(Role).filter(Role.name == name).first()
        if not role:
            role = Role(name=name, description=descriptions[name], permissions=perms)
            db.add(role)
            db.flush()
        roles[name] = role
    return roles


class AuthService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = UserRepository(db)

    def register(self, payload: RegisterRequest, ip_address: str = "127.0.0.1") -> TokenResponse:
        existing = self.repo.get_by_email(payload.email)
        if existing:
            raise ConflictError("An account with this email already exists")

        roles = ensure_default_roles(self.db)
        viewer_role = roles[ROLE_VIEWER]

        user = User(
            email=payload.email.lower().strip(),
            full_name=payload.full_name.strip(),
            hashed_password=hash_password(payload.password),
            role_id=viewer_role.id,
            is_active=True,
            last_login_at=datetime.now(timezone.utc),
        )
        self.db.add(user)
        self.db.flush()

        AuditService.log(
            self.db,
            action="USER_REGISTERED",
            entity_type="user",
            entity_id=user.id,
            user_id=user.id,
            details={"email": user.email, "role": viewer_role.name},
            ip_address=ip_address,
        )
        token_resp = self._issue_tokens(user)
        self.db.commit()
        return token_resp

    def login(self, payload: LoginRequest, ip_address: str = "127.0.0.1") -> TokenResponse:
        user = self.repo.get_by_email(payload.email)
        if not user or not verify_password(payload.password, user.hashed_password):
            raise UnauthorizedError("Invalid email or password")
        if not user.is_active:
            raise UnauthorizedError("User account is deactivated")

        user.last_login_at = datetime.now(timezone.utc)
        AuditService.log(
            self.db,
            action="USER_LOGIN",
            entity_type="user",
            entity_id=user.id,
            user_id=user.id,
            details={"email": user.email, "role": user.role.name},
            ip_address=ip_address,
        )
        token_resp = self._issue_tokens(user)
        self.db.commit()
        return token_resp

    def refresh(self, refresh_token: str) -> TokenResponse:
        payload = decode_token(refresh_token, expected_type="refresh")
        token_hash = hash_token(refresh_token)
        stored = self.repo.get_valid_refresh_token(token_hash)
        if not stored:
            raise UnauthorizedError("Refresh token is invalid, expired, or revoked")

        user = self.repo.get_by_id(stored.user_id)
        if not user or not user.is_active:
            raise UnauthorizedError("User account is inactive or unavailable")

        if str(user.id) != payload.get("sub"):
            raise UnauthorizedError("Token subject mismatch")

        # Rotate refresh token
        stored.revoked = True
        token_resp = self._issue_tokens(user)
        self.db.commit()
        return token_resp

    def logout(self, user: User, refresh_token: str | None = None, ip_address: str = "127.0.0.1") -> None:
        if refresh_token:
            self.repo.revoke_refresh_token(hash_token(refresh_token))
        else:
            self.repo.revoke_all_user_tokens(user.id)

        AuditService.log(
            self.db,
            action="USER_LOGOUT",
            entity_type="user",
            entity_id=user.id,
            user_id=user.id,
            details={"email": user.email},
            ip_address=ip_address,
        )
        self.db.commit()

    def _issue_tokens(self, user: User) -> TokenResponse:
        # Ensure role relationship is loaded
        if user.role is None:
            user = self.repo.get_by_id(user.id)
            if not user:
                raise NotFoundError("User not found")
        access_token, expires_in = create_access_token(user.id, user.email, user.role.name)
        refresh_token, refresh_exp = create_refresh_token(user.id)
        self.repo.save_refresh_token(user.id, hash_token(refresh_token), refresh_exp)
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=expires_in,
            user=user,
        )
