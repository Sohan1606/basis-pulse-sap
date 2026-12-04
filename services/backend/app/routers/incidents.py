"""Incidents router: list, detail, analyze (RCA), remediate."""
from __future__ import annotations

import json
import time

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app import metrics, schemas
from app.ai import analyze_with_ollama, ollama_available
from app.db import get_db
from app.deps import CurrentUser, OperatorOrAdmin, write_audit
from app.models import Incident, IncidentStatus, LogEvent, RcaReport, Severity
from app.remediation import ALLOWED_ACTIONS, execute_action
from app.rule_engine import (
    build_rca,
    classify_text,
    correlate_incidents,
    match_runbooks,
)

router = APIRouter(prefix="/incidents", tags=["incidents"])


@router.get("")
def list_incidents(
    user: CurrentUser,
    db: Session = Depends(get_db),
    status: str | None = Query(default=None),
    severity: str | None = Query(default=None),
    authenticity: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
):
    q = db.query(Incident).order_by(Incident.created_at.desc())
    if status:
        q = q.filter(Incident.status == IncidentStatus(status))
    if severity:
        q = q.filter(Incident.severity == Severity(severity))
    if authenticity:
        from app.models import Authenticity
        q = q.filter(Incident.authenticity == Authenticity(authenticity))
    total = q.count()
    items = q.offset(offset).limit(limit).all()
    return {
        "total": total,
        "items": [_incident_dict(db, i) for i in items],
    }


@router.get("/{incident_id}")
def get_incident(incident_id: str, user: CurrentUser, db: Session = Depends(get_db)):
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    data = _incident_dict(db, incident)
    data["events"] = [
        {
            "id": e.id,
            "received_at": e.received_at,
            "severity": e.severity,
            "authenticity": e.authenticity.value,
            "transaction_code": e.transaction_code,
            "error_code": e.error_code,
            "message": e.message,
        }
        for e in db.query(LogEvent).filter(LogEvent.incident_id == incident_id).order_by(LogEvent.received_at).all()
    ]
    rca = db.query(RcaReport).filter(RcaReport.incident_id == incident_id).first()
    data["rca"] = _rca_dict(rca) if rca else None
    return data


@router.post("/{incident_id}/analyze")
def analyze_incident(incident_id: str, user: CurrentUser, db: Session = Depends(get_db)):
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    event = (
        db.query(LogEvent)
        .filter(LogEvent.incident_id == incident_id)
        .order_by(LogEvent.received_at.desc())
        .first()
    )
    if not event:
        raise HTTPException(status_code=400, detail="Incident has no events to analyze")

    correlated = correlate_incidents(db, incident)
    incident.correlated_incident_ids = json.dumps(correlated)

    # Re-analysis replaces the previous report (one RCA per incident)
    existing = db.query(RcaReport).filter(RcaReport.incident_id == incident_id).first()
    if existing:
        db.delete(existing)
        db.commit()

    started = time.perf_counter()
    report = None
    if ollama_available():
        result = classify_text(event.message, event.transaction_code, event.error_code)
        runbooks = match_runbooks(db, result, event.message)
        report = analyze_with_ollama(db, incident, event, [rb.code for rb in runbooks])
        if report:
            metrics.AI_INFERENCE_TOTAL.labels("OLLAMA_LOCAL", "success").inc()
        else:
            metrics.AI_INFERENCE_TOTAL.labels("OLLAMA_LOCAL", "fallback").inc()
    if report is None:
        report = build_rca(db, incident, event)
        metrics.AI_INFERENCE_TOTAL.labels("DETERMINISTIC_FALLBACK", "success").inc()
    elapsed = time.perf_counter() - started
    metrics.ANALYSIS_LATENCY.observe(elapsed)
    write_audit(db, user.username, "ANALYZE_INCIDENT", target=incident_id, detail={"method": report.inference_method.value, "seconds": round(elapsed, 3)})
    return _rca_dict(report)


@router.post("/{incident_id}/remediate")
def remediate_incident(
    incident_id: str,
    payload: schemas.RemediateRequest,
    user: OperatorOrAdmin,
    db: Session = Depends(get_db),
):
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    if payload.action not in ALLOWED_ACTIONS:
        write_audit(db, user.username, "REMEDIATE:REJECTED", target=payload.action, outcome="DENIED", detail={"reason": "not in allow-list"})
        raise HTTPException(status_code=422, detail={"detail": "Action not in allow-list", "allowed": list(ALLOWED_ACTIONS)})
    try:
        rec = execute_action(db, incident, payload.action, user, approve=payload.approve, note=payload.note)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    metrics.REMEDIATIONS_TOTAL.labels(rec.action, rec.status).inc()
    db.refresh(incident)
    return {"remediation": _remediation_dict(rec), "incident_status": incident.status.value}


@router.get("/{incident_id}/remediations")
def list_remediations(incident_id: str, user: CurrentUser, db: Session = Depends(get_db)):
    from app.models import RemediationAction
    recs = db.query(RemediationAction).filter(RemediationAction.incident_id == incident_id).order_by(RemediationAction.created_at.desc()).all()
    return [_remediation_dict(r) for r in recs]


def _incident_dict(db: Session, i: Incident) -> dict:
    return {
        "id": i.id,
        "created_at": i.created_at,
        "updated_at": i.updated_at,
        "title": i.title,
        "description": i.description,
        "authenticity": i.authenticity.value,
        "source_service": i.source_service,
        "transaction_code": i.transaction_code,
        "error_code": i.error_code,
        "severity": i.severity.value,
        "status": i.status.value,
        "correlated_incident_ids": json.loads(i.correlated_incident_ids or "[]"),
        "event_count": db.query(LogEvent).filter(LogEvent.incident_id == i.id).count(),
    }


def _rca_dict(r: RcaReport) -> dict:
    return {
        "id": r.id,
        "incident_id": r.incident_id,
        "created_at": r.created_at,
        "inference_method": r.inference_method.value,
        "classification": r.classification,
        "root_cause_summary": r.root_cause_summary,
        "supporting_evidence": json.loads(r.supporting_evidence or "[]"),
        "confidence": r.confidence,
        "troubleshooting_steps": json.loads(r.troubleshooting_steps or "[]"),
        "recommended_remediation": r.recommended_remediation,
        "runbook_codes": json.loads(r.runbook_codes or "[]"),
    }


def _remediation_dict(r) -> dict:
    return {
        "id": r.id,
        "incident_id": r.incident_id,
        "action": r.action,
        "requested_by": r.requested_by,
        "approved_by": r.approved_by,
        "status": r.status,
        "before_state": json.loads(r.before_state or "{}"),
        "after_state": json.loads(r.after_state or "{}"),
        "result_detail": r.result_detail,
        "created_at": r.created_at,
        "executed_at": r.executed_at,
    }
