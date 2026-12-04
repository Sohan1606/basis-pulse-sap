"""Unit tests for security primitives."""

from app.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from fastapi import HTTPException


def test_password_hash_roundtrip():
    h = hash_password("s3cret!")
    assert h != "s3cret!"
    assert h.startswith("$2b$")
    assert verify_password("s3cret!", h)
    assert not verify_password("wrong", h)


def test_jwt_roundtrip():
    token, expires = create_access_token("admin", "ADMIN")
    assert expires > 0
    payload = decode_access_token(token)
    assert payload["sub"] == "admin"
    assert payload["role"] == "ADMIN"


def test_jwt_expired_rejected():
    token, _ = create_access_token("admin", "ADMIN", expires_minutes=-1)
    try:
        decode_access_token(token)
        raise AssertionError("expired token must be rejected")
    except HTTPException as e:
        assert e.status_code == 401


def test_jwt_tampered_rejected():
    token, _ = create_access_token("admin", "ADMIN")
    try:
        decode_access_token(token[:-2] + "xx")
        raise AssertionError("tampered token must be rejected")
    except HTTPException as e:
        assert e.status_code == 401
