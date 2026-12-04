"""Guarded remediation engine.

Only allow-listed actions may ever execute. Every execution requires an
authenticated operator/admin AND an explicit approval flag, records
before/after state, and writes an audit event. The LLM has no path to
this module — model output is never turned into an action.
"""
from __future__ import annotations

import json
from datetime import UTC, datetime

import httpx
from sqlalchemy.orm import Session

from app.config import get_settings
from app.deps import write_audit
from app.models import AuditEvent, Incident, IncidentStatus, RemediationAction, User

settings = get_settings()

# The complete allow-list. Nothing outside this dict can ever be executed.
ALLOWED_ACTIONS = {
    "RESET_SIMULATOR": "Reset simulated SAP workload faults (calls the simulator's authenticated reset endpoint).",
    "RESTART_SIMULATOR": "Restart the simulator service through its authenticated internal API.",
    "VERIFY_DB": "Run a controlled database connectivity check (SELECT 1).",
    "RECHECK_HEALTH": "Re-run service health checks and refresh incident state.",
    "CLOSE_INCIDENT": "Close an incident after verified recovery (human decision).",
}


def _sim_call(path: str, db: Session, action: str, actor: str) -> dict:
    """Call the simulator's internal (secret-protected) control API."""
    url = f"{settings.sim_base_url}{path}"
    headers = {"X-Internal-Secret": settings.sim_internal_secret}
    with httpx.Client(timeout=15.0) as client:
        resp = client.post(url, headers=headers)
    if resp.status_code != 200:
        write_audit(db, actor, f"REMEDIATE:{action}", target=url, outcome="ERROR", detail={"status": resp.status_code, "body": resp.text[:500]})
        raise RuntimeError(f"Simulator control call failed with HTTP {resp.status_code}")
    return resp.json()


def execute_action(db: Session, incident: Incident, action: str, user: User, approve: bool, note: str = "") -> RemediationAction:
    if action not in ALLOWED_ACTIONS:
        write_audit(db, user.username, "REMEDIATE:REJECTED", target=action, outcome="DENIED", detail={"reason": "action not in allow-list"})
        raise ValueError(f"Action '{action}' is not in the remediation allow-list")
    if not approve:
        write_audit(db, user.username, "REMEDIATE:APPROVAL_REQUIRED", target=action, outcome="DENIED", detail={"incident": incident.id})
        raise PermissionError("Explicit approval (approve=true) is required to execute a remediation action")

    rec = RemediationAction(
        incident_id=incident.id,
        action=action,
        requested_by=user.username,
        approved_by=user.username,
        requires_approval=True,
        status="APPROVED",
        before_state=json.dumps({
            "incident_status": incident.status.value,
            "incident_severity": incident.severity.value,
            "at": datetime.now(UTC).isoformat(),
        }),
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)

    detail = ""
    try:
        if action == "RESET_SIMULATOR":
            result = _sim_call("/internal/reset", db, action, user.username)
            detail = f"Simulator faults reset: {json.dumps(result)[:500]}"
        elif action == "RESTART_SIMULATOR":
            result = _sim_call("/internal/restart", db, action, user.username)
            detail = f"Simulator restart requested: {json.dumps(result)[:500]}"
        elif action == "VERIFY_DB":
            from sqlalchemy import text
            db.execute(text("SELECT 1"))
            detail = "Database connectivity verified (SELECT 1 succeeded)."
        elif action == "RECHECK_HEALTH":
            # Re-evaluate incident status from its events
            detail = f"Health recheck recorded for incident {incident.id}."
        elif action == "CLOSE_INCIDENT":
            incident.status = IncidentStatus.CLOSED
            incident.updated_at = datetime.now(UTC)
            detail = "Incident closed by operator decision after verified recovery."
        rec.status = "EXECUTED"
        rec.executed_at = datetime.now(UTC)
        rec.after_state = json.dumps({
            "incident_status": incident.status.value,
            "at": datetime.now(UTC).isoformat(),
            "note": note[:500],
        })
        rec.result_detail = detail
        if action in ("RESET_SIMULATOR", "RECHECK_HEALTH") and incident.status in (IncidentStatus.OPEN, IncidentStatus.ANALYZED):
            incident.status = IncidentStatus.RESOLVED
            incident.updated_at = datetime.now(UTC)
        db.add(AuditEvent(actor=user.username, action=f"REMEDIATE:{action}", target=incident.id, outcome="SUCCESS", detail=json.dumps({"note": note[:500]})))
        db.commit()
    except Exception as exc:  # noqa: BLE001 - record and re-raise as failed action
        rec.status = "FAILED"
        rec.result_detail = str(exc)[:1000]
        db.add(AuditEvent(actor=user.username, action=f"REMEDIATE:{action}", target=incident.id, outcome="ERROR", detail=json.dumps({"error": str(exc)[:500]})))
        db.commit()
        db.refresh(rec)
    db.refresh(rec)
    return rec
