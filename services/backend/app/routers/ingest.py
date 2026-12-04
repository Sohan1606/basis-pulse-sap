"""Ingest router: receives validated log events from the simulator / collectors."""
from __future__ import annotations

import json

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy.orm import Session

from app import metrics, schemas
from app.config import get_settings
from app.db import get_db
from app.deps import verify_ingest_secret
from app.models import Authenticity, LogEvent
from app.rule_engine import classify_text, create_incident_from_event

settings = get_settings()
router = APIRouter(prefix="/ingest", tags=["ingest"])
_ingest_limiter = Limiter(key_func=get_remote_address)


@router.post("", response_model=schemas.IngestResponse, status_code=201)
def ingest(
    event: schemas.IngestEvent,
    request: Request,
    db: Session = Depends(get_db),
    x_ingest_secret: str | None = Header(default=None, alias="X-Ingest-Secret"),
):
    verify_ingest_secret(x_ingest_secret)
    # SAP-style events (with a transaction code) MUST be labelled simulated.
    # Refuse attempts to submit SAP transaction data as genuine telemetry.
    if (event.transaction_code or event.error_code) and event.authenticity != "SIMULATED_SAP_ERP_WORKLOAD":
        raise HTTPException(
            status_code=422,
            detail="Events carrying SAP transaction/error codes must be labelled SIMULATED_SAP_ERP_WORKLOAD",
        )
    db_event = LogEvent(
        source_service=event.source_service,
        source_host=event.source_host,
        severity=event.severity,
        authenticity=Authenticity(event.authenticity),
        transaction_code=event.transaction_code,
        error_code=event.error_code,
        message=event.message,
        raw_payload=json.dumps(event.payload),
    )
    db.add(db_event)
    db.commit()
    db.refresh(db_event)

    classification = classify_text(event.message, event.transaction_code, event.error_code)
    incident, created = create_incident_from_event(db, db_event)
    db.refresh(db_event)

    metrics.INGEST_EVENTS_TOTAL.labels(event.authenticity, event.severity).inc()
    if created:
        metrics.INCIDENTS_TOTAL.labels(incident.severity.value, incident.authenticity.value).inc()
    metrics.INCIDENTS_OPEN.set(_open_count(db))
    return schemas.IngestResponse(
        event_id=db_event.id,
        incident_id=incident.id if incident else None,
        classified=classification.matched,
        severity=incident.severity.value if incident else event.severity,
        error_code=classification.error_code,
        runbook_codes=classification.runbook_codes,
    )


def _open_count(db: Session) -> int:
    from app.models import Incident, IncidentStatus
    return db.query(Incident).filter(Incident.status.in_([IncidentStatus.OPEN, IncidentStatus.ANALYZED, IncidentStatus.REMEDIATING])).count()
