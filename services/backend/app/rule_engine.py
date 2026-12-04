"""Layer 1: deterministic rule engine.

Classifies SAP-style error signatures, assigns severity, correlates incidents
by service + time window, matches runbooks, and produces structured RCA.
This layer works with no AI model and no network access.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from app.models import (
    Incident,
    IncidentStatus,
    InferenceMethod,
    LogEvent,
    RcaReport,
    Runbook,
    Severity,
)

# Known SAP-style signatures. Matching is done on normalized uppercase text.
SIGNATURES: list[dict] = [
    {
        "error_code": "TSV_TNEW_PAGE_ALLOC_FAILED",
        "match": ["TSV_TNEW_PAGE_ALLOC_FAILED"],
        "transaction_codes": ["ST22", "SM21"],
        "severity": Severity.CRITICAL,
        "classification": "ABAP short dump — extended memory / page allocation failure",
        "root_cause": (
            "An ABAP work process could not allocate a new memory page "
            "(TSV_TNEW_PAGE_ALLOC_FAILED). Typical causes: exhausted extended memory "
            "(em/global), mis-sized SAP memory parameters (PHYS_MEMSIZE / EM_MAX), "
            "or a memory leak in a long-running work process."
        ),
        "steps": [
            "Open ST22 and inspect the short dump for the affected work process and program.",
            "Check SM21 / system log for memory warnings around the dump timestamp.",
            "Review instance profile memory parameters (em/max,ztta/roll_extension etc.) via RZ10/RZ11.",
            "Check OS-level memory pressure with SM50/SM66 and the OS collector (SAPHOSTAGENT).",
            "If a specific program is implicated, review its memory usage; otherwise restart the affected work process (SM50) as a safe containment step.",
        ],
        "remediation_hint": "Increase/review SAP memory parameters or restart the affected work process; monitor em usage.",
        "runbook": "RB-ST22-MEMORY",
    },
    {
        "error_code": "TIME_OUT",
        "match": ["TIME_OUT", "TIME OUT"],
        "transaction_codes": ["ST22", "SM37"],
        "severity": Severity.MAJOR,
        "classification": "ABAP runtime timeout",
        "root_cause": (
            "A dialog or background process exceeded rdisp/max_wprun_time / "
            "rdisp/plugin_auto_logout. Often caused by expensive DB reads, lock waits, "
            "or long-running reports."
        ),
        "steps": [
            "Open ST22 to find the timed-out program and user.",
            "Check DB02/ST04 for expensive SQL or missing indexes on the selection.",
            "Review lock entries (SM12) for blocking enqueues.",
            "Consider running the report as a background job (SM36/SM37) instead of dialog.",
        ],
        "remediation_hint": "Optimize the statement or reschedule as a background job; review timeout profile parameters.",
        "runbook": "RB-ST22-TIMEOUT",
    },
    {
        "error_code": "DBSQL_SQL_ERROR",
        "match": ["DBSQL_SQL_ERROR", "SQL_ERROR"],
        "transaction_codes": ["ST22", "ST04"],
        "severity": Severity.CRITICAL,
        "classification": "Database SQL error during ABAP execution",
        "root_cause": (
            "The database returned a SQL error to the ABAP stack. Common causes: "
            "missing table/index, lock/table-space exhaustion, or invalid SQL after a "
            "transport. Inspect the accompanying SQL statement and DB error text."
        ),
        "steps": [
            "Open ST22 and read the SQL statement + database error code in the dump.",
            "Check ST04/DBACOCKPIT for the failing SQL and database-side error.",
            "Verify table existence and indexes (SE11/DDIC); check tablespace growth (DB02).",
            "Check for lock contention (SM12) or long-running DB transactions.",
        ],
        "remediation_hint": "Fix the data dictionary object or SQL; resolve DB-side resource exhaustion.",
        "runbook": "RB-ST22-DBSQL",
    },
    {
        "error_code": "SM37_JOB_FAILED",
        "match": ["JOB_FAILED", "BACKGROUND_JOB_FAILED", "JOB CANCELLED"],
        "transaction_codes": ["SM37", "SM36"],
        "severity": Severity.MAJOR,
        "classification": "Background job (SM37) failure",
        "root_cause": (
            "A scheduled background job ended with an error or was cancelled. "
            "Inspect the job log (SM37 -> Job -> Steps) for the failing step and ABAP error."
        ),
        "steps": [
            "Open SM37, select the failed job, and read the spool/job log for the failing step.",
            "Check ST22 if the job produced a short dump.",
            "Verify job preconditions: variants, authorizations, printer, and RFC destinations.",
            "Release the job again (SM37) after fixing the step error, or reschedule with SM36.",
        ],
        "remediation_hint": "Fix the failing step and re-release the job from SM37.",
        "runbook": "RB-SM37-JOB",
    },
    {
        "error_code": "SM58_TRFC_FAILED",
        "match": ["TRFC_FAILED", "RFC_COMMUNICATION_FAILURE", "SM58"],
        "transaction_codes": ["SM58"],
        "severity": Severity.MAJOR,
        "classification": "Transactional RFC (SM58) communication failure",
        "root_cause": (
            "A queued tRFC call could not be delivered to the target system. "
            "Common causes: target system down, RFC destination misconfigured (SM59), "
            "or network/firewall blocking the target port."
        ),
        "steps": [
            "Open SM58 and inspect the failing LUW/queue entries.",
            "Test the RFC destination in SM59 (connection test + logon test).",
            "Verify network reachability to the target host/port from the app server.",
            "Reprocess or delete the queue entries after restoring connectivity (SM58).",
        ],
        "remediation_hint": "Restore the RFC destination connectivity, then reprocess SM58 queue entries.",
        "runbook": "RB-SM58-TRFC",
    },
    {
        "error_code": "HANA_INDEXSERVER_MEM",
        "match": ["INDEXSERVER", "MEMORY_ALLOC", "ALLOC_FAILED", "OOM"],
        "transaction_codes": ["HANA_MEM", "M_SERVICE_MEMORY"],
        "severity": Severity.CRITICAL,
        "classification": "HANA indexserver memory allocation failure",
        "root_cause": (
            "The SAP HANA indexserver could not allocate memory. Check M_SERVICE_MEMORY "
            "and the indexserver trace for allocation failures, table growth, or "
            "unloading pressure. Review global allocation limit vs host RAM."
        ),
        "steps": [
            "Check HANA M_SERVICE_MEMORY / M_HOST_RESOURCE_UTILIZATION for memory pressure.",
            "Review the indexserver trace (global.ini -> trace) for allocation failures.",
            "Check for large column-store tables needing unload; review expensive queries in M_EXPENSIVE_STATEMENTS.",
            "If safe, restart the indexserver service (HDB stop/start) as a last resort with DBA approval.",
        ],
        "remediation_hint": "Free memory (unload tables, kill expensive statements) or raise allocation limit within host RAM.",
        "runbook": "RB-HANA-MEM",
    },
    {
        "error_code": "DB_CONNECTIVITY_FAILED",
        "match": ["CONNECTIVITY", "CONNECTION REFUSED", "CONNECTION RESET", "DBCONNECT", "CANNOT CONNECT"],
        "transaction_codes": ["DB13", "SM21"],
        "severity": Severity.CRITICAL,
        "classification": "Application-to-database connectivity failure",
        "root_cause": (
            "The application server cannot reach the database. Verify the DB host/port, "
            "listener status, firewall rules, and credentials in the secure store."
        ),
        "steps": [
            "Verify the database listener is up on the app server (tnsping / sqlplus / psql).",
            "Check firewall/security group rules between app server and DB host.",
            "Review the DB alert log and listener log for rejects.",
            "Confirm DB credentials in the secure user store (DBCON).",
        ],
        "remediation_hint": "Restore network path/listener or fix credentials; verify with a controlled connection test.",
        "runbook": "RB-DB-CONNECT",
    },
    {
        "error_code": "SERVICE_UNAVAILABLE",
        "match": ["SERVICE UNAVAILABLE", "503", "HEALTH_CHECK_FAILED", "UNREACHABLE", "CONNECTION TIMEOUT"],
        "transaction_codes": ["SMICM", "SICF"],
        "severity": Severity.CRITICAL,
        "classification": "Service availability failure (HTTP/ICM)",
        "root_cause": (
            "A monitored service stopped responding to health checks. Could be a stopped "
            "work process, crashed service, exhausted ICM queue, or host-level outage."
        ),
        "steps": [
            "Check SMICM / SM50 for ICM and work process status.",
            "Review the service/process OS-level status and logs.",
            "Test local HTTP endpoint and load balancer/web dispatcher health.",
            "Restart the affected service via the controlled runbook, then recheck health.",
        ],
        "remediation_hint": "Restart the affected service through the guarded remediation workflow and recheck health.",
        "runbook": "RB-SVC-AVAIL",
    },
]


@dataclass
class ClassificationResult:
    error_code: str | None
    severity: Severity
    classification: str
    transaction_codes: list[str] = field(default_factory=list)
    runbook_codes: list[str] = field(default_factory=list)
    matched: bool = False


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").upper())


def classify_text(message: str, transaction_code: str | None = None, error_code: str | None = None) -> ClassificationResult:
    text = _normalize(message)
    hint = _normalize(error_code or "")
    haystack = f"{hint} {text}"
    for sig in SIGNATURES:
        for needle in sig["match"]:
            if _normalize(needle) in haystack:
                tcs = list(sig["transaction_codes"])
                if transaction_code and transaction_code.upper() not in [t.upper() for t in tcs]:
                    tcs.insert(0, transaction_code.upper())
                return ClassificationResult(
                    error_code=sig["error_code"],
                    severity=sig["severity"],
                    classification=sig["classification"],
                    transaction_codes=tcs,
                    runbook_codes=[sig["runbook"]],
                    matched=True,
                )
    # Unmatched but still structured
    sev = Severity.CRITICAL if any(k in haystack for k in ("CRITICAL", "FATAL", "DOWN")) else Severity.WARNING
    return ClassificationResult(
        error_code=error_code,
        severity=sev,
        classification="Unclassified operational event",
        transaction_codes=[transaction_code.upper()] if transaction_code else [],
        runbook_codes=[],
        matched=False,
    )


def match_runbooks(db: Session, result: ClassificationResult, message: str) -> list[Runbook]:
    text = _normalize(message)
    matched: list[Runbook] = []
    for rb in db.query(Runbook).filter(Runbook.is_active.is_(True)).all():
        sigs = json.loads(rb.error_signatures or "[]")
        if any(_normalize(s) in text for s in sigs):
            matched.append(rb)
    codes = {rb.code for rb in matched}
    for code in result.runbook_codes:
        if code not in codes:
            rb = db.query(Runbook).filter(Runbook.code == code).first()
            if rb:
                matched.append(rb)
    return matched


def correlate_incidents(db: Session, incident: Incident, window_seconds: int = 300) -> list[str]:
    """Correlate incidents from the same service within a time window."""
    window_start = incident.created_at - timedelta(seconds=window_seconds)
    window_end = incident.created_at + timedelta(seconds=window_seconds)
    others = (
        db.query(Incident)
        .filter(
            Incident.id != incident.id,
            Incident.source_service == incident.source_service,
            Incident.created_at >= window_start,
            Incident.created_at <= window_end,
        )
        .all()
    )
    return [o.id for o in others]


def build_rca(db: Session, incident: Incident, event: LogEvent) -> RcaReport:
    """Deterministic RCA. This is the Layer-1 engine and the Layer-3 fallback."""
    result = classify_text(event.message, event.transaction_code, event.error_code)
    runbooks = match_runbooks(db, result, event.message)
    steps: list[str] = []
    for rb in runbooks:
        steps.extend(json.loads(rb.steps or "[]"))
    if not steps and result.matched:
        sig = next(s for s in SIGNATURES if s["error_code"] == result.error_code)
        steps = list(sig["steps"])
    evidence = [
        f"error_code={result.error_code or 'n/a'}",
        f"transaction_code={event.transaction_code or 'n/a'}",
        f"source_service={event.source_service}",
        f"authenticity={event.authenticity.value}",
        f"message_excerpt={event.message[:200]}",
    ]
    sig = next((s for s in SIGNATURES if s["error_code"] == result.error_code), None)
    root_cause = sig["root_cause"] if sig else (
        "No known signature matched; treat as an unclassified event and inspect raw logs."
    )
    remediation = sig["remediation_hint"] if sig else "Manual investigation required; no automated remediation is safe for unclassified events."
    report = RcaReport(
        incident_id=incident.id,
        inference_method=InferenceMethod.DETERMINISTIC_FALLBACK,
        classification=result.classification,
        root_cause_summary=root_cause,
        supporting_evidence=json.dumps(evidence),
        confidence=0.95 if result.matched else 0.3,
        troubleshooting_steps=json.dumps(steps),
        recommended_remediation=remediation,
        runbook_codes=json.dumps([rb.code for rb in runbooks] or result.runbook_codes),
    )
    db.add(report)
    incident.status = IncidentStatus.ANALYZED
    incident.updated_at = datetime.now(UTC)
    db.commit()
    db.refresh(report)
    return report


def create_incident_from_event(db: Session, event: LogEvent) -> tuple[Incident, bool]:
    """Create or update an incident for an incoming event. Returns (incident, created)."""
    result = classify_text(event.message, event.transaction_code, event.error_code)
    # Reuse an open incident with the same error_code+service within 15 min (dedupe)
    dedupe_start = datetime.now(UTC) - timedelta(minutes=15)
    existing = (
        db.query(Incident)
        .filter(
            Incident.source_service == event.source_service,
            Incident.error_code == result.error_code,
            Incident.status.in_([IncidentStatus.OPEN, IncidentStatus.ANALYZED, IncidentStatus.REMEDIATING]),
            Incident.created_at >= dedupe_start,
        )
        .order_by(Incident.created_at.desc())
        .first()
    )
    if existing:
        event.incident_id = existing.id
        existing.updated_at = datetime.now(UTC)
        db.commit()
        return existing, False
    title = f"{result.error_code or 'EVENT'} on {event.source_service}"
    if event.transaction_code:
        title = f"{event.transaction_code} {result.error_code or 'event'} on {event.source_service}"
    incident = Incident(
        title=title[:512],
        description=event.message[:2000],
        authenticity=event.authenticity,
        source_service=event.source_service,
        transaction_code=event.transaction_code,
        error_code=result.error_code,
        severity=result.severity,
        status=IncidentStatus.OPEN,
    )
    db.add(incident)
    db.flush()
    event.incident_id = incident.id
    db.commit()
    db.refresh(incident)
    return incident, True
