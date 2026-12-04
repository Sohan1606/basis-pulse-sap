"""Runbooks, audit, demo-lab and overview routers."""
from __future__ import annotations

import json
from datetime import UTC, datetime

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, text
from sqlalchemy.orm import Session

from app.ai import ollama_available
from app.config import get_settings
from app.db import get_db
from app.deps import AdminUser, CurrentUser, OperatorOrAdmin, write_audit
from app.models import AuditEvent, Incident, IncidentStatus, LogEvent, Runbook, User

settings = get_settings()
router = APIRouter(tags=["platform"])


# ------------------------------- runbooks ---------------------------------
@router.get("/runbooks")
def list_runbooks(user: CurrentUser, db: Session = Depends(get_db), q: str | None = Query(default=None)):
    query = db.query(Runbook).filter(Runbook.is_active.is_(True))
    if q:
        like = f"%{q}%"
        query = query.filter((Runbook.title.ilike(like)) | (Runbook.code.ilike(like)) | (Runbook.category.ilike(like)))
    return [
        {
            "id": r.id,
            "code": r.code,
            "title": r.title,
            "transaction_codes": json.loads(r.transaction_codes or "[]"),
            "error_signatures": json.loads(r.error_signatures or "[]"),
            "severity_hint": r.severity_hint,
            "category": r.category,
            "steps": json.loads(r.steps or "[]"),
            "sap_notes": r.sap_notes,
        }
        for r in query.order_by(Runbook.code).all()
    ]


# ------------------------------- audit ------------------------------------
@router.get("/audit")
def list_audit(user: AdminUser, db: Session = Depends(get_db), limit: int = Query(default=200, ge=1, le=1000)):
    events = db.query(AuditEvent).order_by(AuditEvent.at.desc()).limit(limit).all()
    return [
        {"id": e.id, "at": e.at, "actor": e.actor, "action": e.action, "target": e.target, "outcome": e.outcome, "detail": json.loads(e.detail or "{}")}
        for e in events
    ]


# ------------------------------- overview ---------------------------------
@router.get("/overview")
def overview(user: CurrentUser, db: Session = Depends(get_db)):
    now = datetime.now(UTC)
    hour_ago = now.timestamp() - 3600
    total_incidents = db.query(Incident).count()
    open_incidents = db.query(Incident).filter(Incident.status.in_([IncidentStatus.OPEN, IncidentStatus.ANALYZED, IncidentStatus.REMEDIATING])).count()
    by_severity = dict(db.query(Incident.severity, func.count(Incident.id)).group_by(Incident.severity).all())
    by_authenticity = dict(db.query(Incident.authenticity, func.count(Incident.id)).group_by(Incident.authenticity).all())
    events_last_hour = db.query(LogEvent).filter(LogEvent.received_at >= datetime.fromtimestamp(hour_ago, tz=UTC)).count()
    recent = db.query(Incident).order_by(Incident.created_at.desc()).limit(10).all()
    db_up = 1
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_up = 0
        db.rollback()
    return {
        "service": "basispulse-backend",
        "time": now,
        "database_up": bool(db_up),
        "ai_enabled": settings.ai_enabled,
        "ai_available": ollama_available(),
        "inference_method": "OLLAMA_LOCAL" if ollama_available() else "DETERMINISTIC_FALLBACK",
        "totals": {
            "incidents": total_incidents,
            "open_incidents": open_incidents,
            "log_events": db.query(LogEvent).count(),
            "log_events_last_hour": events_last_hour,
            "runbooks": db.query(Runbook).count(),
            "users": db.query(User).count(),
        },
        "incidents_by_severity": {k.value if hasattr(k, "value") else str(k): v for k, v in by_severity.items()},
        "incidents_by_authenticity": {k.value if hasattr(k, "value") else str(k): v for k, v in by_authenticity.items()},
        "recent_incidents": [
            {
                "id": i.id,
                "created_at": i.created_at,
                "title": i.title,
                "severity": i.severity.value,
                "status": i.status.value,
                "authenticity": i.authenticity.value,
                "error_code": i.error_code,
                "source_service": i.source_service,
            }
            for i in recent
        ],
    }


# ------------------------------- demo lab ---------------------------------
@router.get("/demo/scenarios")
def list_scenarios(user: CurrentUser):
    """Return the simulator's scenario catalog (static, from the simulator service definition)."""
    return {"scenarios": [
        {"id": "st22_tsv_tnew", "label": "ST22 — TSV_TNEW_PAGE_ALLOC_FAILED (memory)", "authenticity": "SIMULATED_SAP_ERP_WORKLOAD"},
        {"id": "st22_timeout", "label": "ST22 — TIME_OUT", "authenticity": "SIMULATED_SAP_ERP_WORKLOAD"},
        {"id": "st22_dbsql", "label": "ST22 — DBSQL_SQL_ERROR", "authenticity": "SIMULATED_SAP_ERP_WORKLOAD"},
        {"id": "sm37_job_failed", "label": "SM37 — background job failure", "authenticity": "SIMULATED_SAP_ERP_WORKLOAD"},
        {"id": "sm58_trfc", "label": "SM58 — transactional RFC failure", "authenticity": "SIMULATED_SAP_ERP_WORKLOAD"},
        {"id": "hana_indexserver_mem", "label": "HANA-style indexserver memory error", "authenticity": "SIMULATED_SAP_ERP_WORKLOAD"},
        {"id": "db_connectivity", "label": "Application DB connectivity failure", "authenticity": "SIMULATED_SAP_ERP_WORKLOAD"},
        {"id": "service_unavailable", "label": "Service availability failure", "authenticity": "SIMULATED_SAP_ERP_WORKLOAD"},
        {"id": "injection_probe", "label": "Prompt-injection probe (hostile log text)", "authenticity": "SIMULATED_SAP_ERP_WORKLOAD"},
    ]}


@router.post("/demo/scenarios/{scenario_id}")
def inject_scenario(scenario_id: str, user: OperatorOrAdmin, db: Session = Depends(get_db)):
    """Forward a scenario injection to the simulator, which emits a labelled event to /ingest."""
    write_audit(db, user.username, "DEMO_INJECT", target=scenario_id)
    try:
        with httpx.Client(timeout=15.0) as client:
            resp = client.post(
                f"{settings.sim_base_url}/scenarios/{scenario_id}/inject",
                headers={"X-Internal-Secret": settings.sim_internal_secret},
            )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Simulator unreachable: {exc}") from exc
    if resp.status_code == 404:
        raise HTTPException(status_code=404, detail=f"Unknown scenario '{scenario_id}'")
    if resp.status_code != 200:
        raise HTTPException(status_code=502, detail=f"Simulator returned HTTP {resp.status_code}: {resp.text[:300]}")
    return resp.json()


@router.post("/demo/reset")
def demo_reset(user: OperatorOrAdmin, db: Session = Depends(get_db)):
    write_audit(db, user.username, "DEMO_RESET")
    try:
        with httpx.Client(timeout=15.0) as client:
            resp = client.post(
                f"{settings.sim_base_url}/internal/reset",
                headers={"X-Internal-Secret": settings.sim_internal_secret},
            )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Simulator unreachable: {exc}") from exc
    return {"simulator_reset": resp.status_code == 200, "detail": resp.text[:300]}


# ------------------------------- config (read-only) ----------------------
@router.get("/config")
def get_config(user: CurrentUser):
    """Non-secret runtime configuration view."""
    return {
        "ai_enabled": settings.ai_enabled,
        "ai_available": ollama_available(),
        "ollama_base_url": settings.ollama_base_url if settings.ai_enabled else None,
        "ollama_model": settings.ollama_model if settings.ai_enabled else None,
        "inference_method": "OLLAMA_LOCAL" if ollama_available() else "DETERMINISTIC_FALLBACK",
        "rate_limit_per_minute": settings.rate_limit_per_minute,
        "access_token_expire_minutes": settings.access_token_expire_minutes,
        "cors_origins": settings.cors_origin_list,
        "allowed_remediation_actions": [],  # filled below without descriptions leaking secrets
        "authenticity_labels": ["GENUINE_LOCAL_INFRA", "GENUINE_SAP_CLOUD_CONNECTOR", "GENUINE_SAP_BTP", "SIMULATED_SAP_ERP_WORKLOAD"],
    }
