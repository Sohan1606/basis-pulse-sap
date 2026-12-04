"""FastAPI dependencies: current user, RBAC guards, audit helper, ingest auth."""
from __future__ import annotations

import json
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import AuditEvent, Role, User
from app.security import decode_access_token

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing bearer token")
    payload = decode_access_token(credentials.credentials)
    user = db.query(User).filter(User.username == payload.get("sub"), User.is_active.is_(True)).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive")
    return user


def require_role(*roles: Role):
    def guard(user: Annotated[User, Depends(get_current_user)]) -> User:
        if user.role not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"Role {user.role.value} is not permitted to perform this action")
        return user
    return guard


CurrentUser = Annotated[User, Depends(get_current_user)]
AdminUser = Annotated[User, Depends(require_role(Role.ADMIN))]
OperatorOrAdmin = Annotated[User, Depends(require_role(Role.OPERATOR, Role.ADMIN))]


def verify_ingest_secret(x_ingest_secret: Annotated[str | None, Header(alias="X-Ingest-Secret")] = None,
                         settings_secret: str | None = None) -> None:
    from app.config import get_settings
    expected = settings_secret or get_settings().ingest_secret
    if x_ingest_secret is None or x_ingest_secret != expected:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or missing ingest secret")


def write_audit(db: Session, actor: str, action: str, target: str = "", outcome: str = "SUCCESS", detail: dict | None = None) -> None:
    db.add(AuditEvent(actor=actor, action=action, target=target, outcome=outcome, detail=json.dumps(detail or {})))
    db.commit()
