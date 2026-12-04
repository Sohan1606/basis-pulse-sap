"""Auth router: login -> JWT."""
from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import schemas
from app.db import get_db
from app.deps import CurrentUser, write_audit
from app.models import User
from app.security import create_access_token, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=schemas.Token)
def login(payload: schemas.LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == payload.username).first()
    if not user or not verify_password(payload.password, user.hashed_password) or not user.is_active:
        # Audit failed logins without leaking which part failed
        write_audit(db, payload.username, "LOGIN", outcome="DENIED", detail={"reason": "bad credentials"})
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect username or password")
    user.last_login_at = datetime.now(UTC)
    db.commit()
    token, expires_in = create_access_token(user.username, user.role.value)
    write_audit(db, user.username, "LOGIN", outcome="SUCCESS")
    return schemas.Token(access_token=token, expires_in=expires_in, role=user.role.value, username=user.username)


@router.get("/me")
def me(user: CurrentUser):
    return {"username": user.username, "role": user.role.value, "email": user.email}
