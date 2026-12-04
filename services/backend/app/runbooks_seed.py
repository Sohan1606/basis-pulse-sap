"""Curated SAP Basis troubleshooting runbooks, seeded into the database.

These are educational, generic runbooks written from public SAP Basis
concepts (ST22, SM37, SM58, SM21, HANA memory views). They are not copied
from licensed SAP documentation.
"""
from __future__ import annotations

import json

from sqlalchemy.orm import Session

from app.models import Runbook

RUNBOOKS = [
    {
        "code": "RB-ST22-MEMORY",
        "title": "ST22 short dump — TSV_TNEW_PAGE_ALLOC_FAILED (memory allocation)",
        "transaction_codes": ["ST22", "SM21", "SM50"],
        "error_signatures": ["TSV_TNEW_PAGE_ALLOC_FAILED"],
        "severity_hint": "CRITICAL",
        "category": "ABAP runtime / memory",
        "steps": [
            "ST22: open the dump, note timestamp, user, program, and work process type.",
            "SM21: check system log entries around the same time for memory warnings.",
            "RZ11/RZ10: review em/global and ztta/roll_extension settings against SAP sizing notes.",
            "OS level: check free memory and swap on the app server host.",
            "If one work process is affected, restart it via SM50 (safe containment).",
        ],
        "sap_notes": "TSV_TNEW_PAGE_ALLOC_FAILED is a classic extended-memory exhaustion dump in SAP Basis operations.",
    },
    {
        "code": "RB-ST22-TIMEOUT",
        "title": "ST22 short dump — TIME_OUT",
        "transaction_codes": ["ST22", "SM37", "ST04"],
        "error_signatures": ["TIME_OUT"],
        "severity_hint": "MAJOR",
        "category": "ABAP runtime / performance",
        "steps": [
            "ST22: identify the timed-out program and the statement that was running.",
            "ST04/DB02: check for expensive SQL, missing statistics or indexes.",
            "SM12: check for enqueue lock waits blocking the process.",
            "Move long reports to background processing (SM36) or tune rdisp/max_wprun_time with Basis review.",
        ],
        "sap_notes": "Dialog timeouts are usually a symptom of expensive SQL or lock contention, not a timeout-parameter bug.",
    },
    {
        "code": "RB-ST22-DBSQL",
        "title": "ST22 short dump — DBSQL_SQL_ERROR",
        "transaction_codes": ["ST22", "ST04", "DB02"],
        "error_signatures": ["DBSQL_SQL_ERROR"],
        "severity_hint": "CRITICAL",
        "category": "database",
        "steps": [
            "ST22: read the SQL statement and the database error code in the dump details.",
            "DBACOCKPIT/ST04: replay the SQL and read the DB-side error message.",
            "DB02: check tablespace fill level and growth; add space if exhausted.",
            "SE11: verify the referenced table/index exists after transports.",
        ],
        "sap_notes": "Always pair the ABAP dump with the database-side error; the DB error is the authoritative one.",
    },
    {
        "code": "RB-SM37-JOB",
        "title": "SM37 background job failure",
        "transaction_codes": ["SM37", "SM36", "ST22"],
        "error_signatures": ["JOB_FAILED", "BACKGROUND_JOB_FAILED"],
        "severity_hint": "MAJOR",
        "category": "background processing",
        "steps": [
            "SM37: open the job, switch to the job log and read the failing step's spool.",
            "If a dump exists, analyze it in ST22.",
            "Check step preconditions: variant, authorization, RFC destination, printer.",
            "After fixing, release the job again (SM37) or reschedule via SM36.",
        ],
        "sap_notes": "Most SM37 failures are a failing step, not the scheduler itself; read the step log first.",
    },
    {
        "code": "RB-SM58-TRFC",
        "title": "SM58 transactional RFC failure",
        "transaction_codes": ["SM58", "SM59"],
        "error_signatures": ["TRFC_FAILED", "RFC_COMMUNICATION_FAILURE"],
        "severity_hint": "MAJOR",
        "category": "integration",
        "steps": [
            "SM58: inspect the queued LUWs and the error text per entry.",
            "SM59: run connection and logon tests against the RFC destination.",
            "From the OS, test TCP reachability to the target port.",
            "After restoring connectivity, reprocess the queue in SM58; delete only with approval.",
        ],
        "sap_notes": "tRFC queues are designed to survive target outages — verify connectivity before touching the queue.",
    },
    {
        "code": "RB-HANA-MEM",
        "title": "SAP HANA indexserver memory allocation failure",
        "transaction_codes": ["HANA Studio", "M_SERVICE_MEMORY"],
        "error_signatures": ["INDEXSERVER", "ALLOC_FAILED", "OOM"],
        "severity_hint": "CRITICAL",
        "category": "HANA database",
        "steps": [
            "Query M_SERVICE_MEMORY and M_HOST_RESOURCE_UTILIZATION for memory pressure.",
            "Check the indexserver trace for allocation failure details.",
            "M_EXPENSIVE_STATEMENTS: identify and, if safe, cancel expensive statements.",
            "Consider unloading large column tables; review global allocation limit vs host RAM.",
            "Service restart is a last resort and requires DBA approval.",
        ],
        "sap_notes": "HANA memory issues are diagnosed from M_* monitoring views, not from guessing parameters.",
    },
    {
        "code": "RB-DB-CONNECT",
        "title": "Application database connectivity failure",
        "transaction_codes": ["DB13", "SM21", "DBCON"],
        "error_signatures": ["CONNECTION REFUSED", "CANNOT CONNECT", "DBCONNECT"],
        "severity_hint": "CRITICAL",
        "category": "database connectivity",
        "steps": [
            "From the app server, test the DB listener (ping tnsping / TCP connect to DB port).",
            "Check firewall rules between app server and database host.",
            "Review DB listener and alert logs for rejects.",
            "Verify credentials in the secure store (transaction DBCON).",
        ],
        "sap_notes": "Connectivity failures are almost always network path, listener state, or credentials — check in that order.",
    },
    {
        "code": "RB-SVC-AVAIL",
        "title": "Service availability failure / health check failure",
        "transaction_codes": ["SMICM", "SM50", "SICF"],
        "error_signatures": ["SERVICE UNAVAILABLE", "HEALTH_CHECK_FAILED", "UNREACHABLE"],
        "severity_hint": "CRITICAL",
        "category": "availability",
        "steps": [
            "SM50/SMICM: check work process and ICM status.",
            "OS level: verify the service process is running and listening.",
            "Test the local HTTP endpoint directly, then through any dispatcher.",
            "Restart the affected service via the guarded remediation workflow and recheck health.",
        ],
        "sap_notes": "Verify at each layer (process, port, HTTP, dispatcher) before restarting anything.",
    },
]


def seed_runbooks(db: Session) -> int:
    """Insert runbooks if missing. Returns number of runbooks present after seeding."""
    for rb in RUNBOOKS:
        exists = db.query(Runbook).filter(Runbook.code == rb["code"]).first()
        if not exists:
            db.add(
                Runbook(
                    code=rb["code"],
                    title=rb["title"],
                    transaction_codes=json.dumps(rb["transaction_codes"]),
                    error_signatures=json.dumps(rb["error_signatures"]),
                    severity_hint=rb["severity_hint"],
                    category=rb["category"],
                    steps=json.dumps(rb["steps"]),
                    sap_notes=rb["sap_notes"],
                )
            )
    db.commit()
    return db.query(Runbook).count()
