"""BasisPulse AI backend - FastAPI application entrypoint.

Run locally (tests):  uvicorn app.main:app --reload
In Docker:            uvicorn app.main:app --host 0.0.0.0 --port 8000
"""
from __future__ import annotations

import logging
import os
import time
from contextlib import asynccontextmanager
from datetime import UTC
from logging.handlers import RotatingFileHandler

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address

from app import metrics
from app.config import get_settings
from app.db import Base, SessionLocal, engine
from app.models import Role, User
from app.routers import auth, incidents, ingest, platform
from app.runbooks_seed import seed_runbooks
from app.security import hash_password

settings = get_settings()
logging.basicConfig(level=getattr(logging, settings.log_level.upper(), logging.INFO))
logger = logging.getLogger("basispulse.backend")


def _configure_file_logging(path: str | None) -> bool:
    if not path:
        return False
    try:
        os.umask(0o007)
        handler = RotatingFileHandler(path, maxBytes=10_000_000, backupCount=3, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
        logging.getLogger().addHandler(handler)
        return True
    except OSError as exc:
        logger.error("Cannot initialize backend log file %s: %s", path, exc)
        return False


LOG_FILE_READY = _configure_file_logging(os.getenv("BASISPULSE_LOG_FILE"))


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create schema (in production compose, Alembic migrations are applied by
    # the entrypoint; create_all here makes local dev/test frictionless).
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_runbooks(db)
        _seed_users(db)
        logger.info("Database schema ready; runbooks seeded; users ensured.")
    finally:
        db.close()
    yield
    logger.info("Shutting down.")


def _seed_users(db) -> None:
    seeds = [
        ("admin", "admin@basispulse.local", settings.basispulse_admin_password, Role.ADMIN),
        ("operator", "operator@basispulse.local", settings.basispulse_operator_password, Role.OPERATOR),
        ("viewer", "viewer@basispulse.local", settings.basispulse_viewer_password, Role.VIEWER),
    ]
    for username, email, password, role in seeds:
        user = db.query(User).filter(User.username == username).first()
        if not user:
            db.add(User(username=username, email=email, hashed_password=hash_password(password), role=role))
        elif settings.app_env == "development":
            # In development keep the seeded passwords in sync with .env for convenience
            user.hashed_password = hash_password(password)
            user.role = role
            user.is_active = True
    db.commit()


app = FastAPI(
    title="BasisPulse AI - Backend API",
    description="AI-assisted SAP-style infrastructure monitoring, RCA and guarded remediation.",
    version="1.0.0",
    lifespan=lifespan,
)

app.state.limiter = Limiter(key_func=get_remote_address, default_limits=[f"{settings.rate_limit_per_minute}/minute"])
app.add_middleware(SlowAPIMiddleware)


@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    return JSONResponse(status_code=429, content={"detail": "Rate limit exceeded. Slow down.", "code": "RATE_LIMITED"})


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Ingest-Secret"],
)


@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    path = request.url.path
    # Keep label cardinality bounded
    if path.startswith("/api/v1/incidents/"):
        path = "/api/v1/incidents/{id}"
    elif path.startswith("/api/v1/demo/scenarios/"):
        path = "/api/v1/demo/scenarios/{id}"
    start = time.perf_counter()
    response = await call_next(request)
    elapsed = time.perf_counter() - start
    metrics.REQUESTS_TOTAL.labels(path, request.method, str(response.status_code)).inc()
    metrics.REQUEST_LATENCY.labels(path, request.method).observe(elapsed)
    return response


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    # Safe error response: no internals leaked
    return JSONResponse(status_code=500, content={"detail": "Internal server error", "code": "INTERNAL_ERROR"})


api = FastAPI()
api.include_router(auth.router)
api.include_router(ingest.router)
api.include_router(incidents.router)
api.include_router(platform.router)


@api.get("/health", tags=["health"])
def health():
    from sqlalchemy import text
    db_status = "up"
    try:
        db = SessionLocal()
        try:
            db.execute(text("SELECT 1"))
            metrics.DB_UP.set(1)
        finally:
            db.close()
    except Exception:
        db_status = "down"
        metrics.DB_UP.set(0)
    from datetime import datetime

    from app.ai import ollama_available
    return {
        "status": "ok" if db_status == "up" else "degraded",
        "service": "basispulse-backend",
        "version": "1.0.0",
        "time": datetime.now(UTC),
        "database": db_status,
        "logging": {"file_sink": "ready" if LOG_FILE_READY else "console_only"},
        "ai": {
            "enabled": settings.ai_enabled,
            "available": ollama_available(),
            "method": "OLLAMA_LOCAL" if ollama_available() else "DETERMINISTIC_FALLBACK",
        },
    }


app.mount("/api/v1", api)


@app.get("/metrics", response_class=PlainTextResponse, tags=["metrics"])
def prometheus_metrics():
    return PlainTextResponse(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/", tags=["root"])
def root():
    return {
        "service": "BasisPulse AI",
        "tagline": "Monitor. Investigate. Diagnose. Recover.",
        "docs": "/api/v1/docs",
        "openapi": "/api/v1/openapi.json",
        "health": "/api/v1/health",
        "metrics": "/metrics",
    }
