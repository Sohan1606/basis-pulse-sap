"""SQLAlchemy ORM models.

Authenticity is a first-class column: every log event carries an
`authenticity` label so simulated SAP data can never be confused with
genuine local infrastructure telemetry.
"""
from __future__ import annotations

import enum
import uuid
from datetime import UTC, datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def utcnow() -> datetime:
    return datetime.now(UTC)


def new_uuid() -> str:
    return uuid.uuid4().hex


class Authenticity(str, enum.Enum):
    GENUINE_LOCAL_INFRA = "GENUINE_LOCAL_INFRA"
    GENUINE_SAP_CLOUD_CONNECTOR = "GENUINE_SAP_CLOUD_CONNECTOR"
    GENUINE_SAP_BTP = "GENUINE_SAP_BTP"
    SIMULATED_SAP_ERP_WORKLOAD = "SIMULATED_SAP_ERP_WORKLOAD"


class Severity(str, enum.Enum):
    INFO = "INFO"
    WARNING = "WARNING"
    MAJOR = "MAJOR"
    CRITICAL = "CRITICAL"


class IncidentStatus(str, enum.Enum):
    OPEN = "OPEN"
    ANALYZING = "ANALYZING"
    ANALYZED = "ANALYZED"
    REMEDIATING = "REMEDIATING"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"


class InferenceMethod(str, enum.Enum):
    OLLAMA_LOCAL = "OLLAMA_LOCAL"
    DETERMINISTIC_FALLBACK = "DETERMINISTIC_FALLBACK"


class Role(str, enum.Enum):
    ADMIN = "ADMIN"
    OPERATOR = "OPERATOR"
    VIEWER = "VIEWER"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    role: Mapped[Role] = mapped_column(Enum(Role), default=Role.VIEWER, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class LogEvent(Base):
    __tablename__ = "log_events"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_uuid)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    source_service: Mapped[str] = mapped_column(String(128), index=True)
    source_host: Mapped[str] = mapped_column(String(128), nullable=True)
    severity: Mapped[str] = mapped_column(String(16), default=Severity.INFO.value, index=True)
    authenticity: Mapped[Authenticity] = mapped_column(Enum(Authenticity), default=Authenticity.GENUINE_LOCAL_INFRA, index=True)
    transaction_code: Mapped[str | None] = mapped_column(String(16), nullable=True, index=True)
    error_code: Mapped[str | None] = mapped_column(String(128), nullable=True)
    message: Mapped[str] = mapped_column(Text)
    raw_payload: Mapped[str] = mapped_column(Text, default="{}")
    incident_id: Mapped[str | None] = mapped_column(String(32), ForeignKey("incidents.id", ondelete="SET NULL"), nullable=True, index=True)

    __table_args__ = (
        Index("ix_log_events_received_source", "received_at", "source_service"),
        Index("ix_log_events_error_code", "error_code"),
    )


class Incident(Base):
    __tablename__ = "incidents"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_uuid)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    title: Mapped[str] = mapped_column(String(512))
    description: Mapped[str] = mapped_column(Text, default="")
    authenticity: Mapped[Authenticity] = mapped_column(Enum(Authenticity), index=True)
    source_service: Mapped[str] = mapped_column(String(128), index=True)
    transaction_code: Mapped[str | None] = mapped_column(String(16), nullable=True)
    error_code: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    severity: Mapped[Severity] = mapped_column(Enum(Severity), default=Severity.WARNING, index=True)
    status: Mapped[IncidentStatus] = mapped_column(Enum(IncidentStatus), default=IncidentStatus.OPEN, index=True)
    correlated_incident_ids: Mapped[str] = mapped_column(Text, default="[]")  # JSON list of ids
    events: Mapped[list[LogEvent]] = relationship("LogEvent", backref="incident", cascade="all, delete-orphan")

    __table_args__ = (Index("ix_incidents_created_severity", "created_at", "severity"),)


class Runbook(Base):
    __tablename__ = "runbooks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(64), unique=True, index=True)  # e.g. RB-ST22-TSV_TNEW
    title: Mapped[str] = mapped_column(String(512))
    transaction_codes: Mapped[str] = mapped_column(Text, default="[]")  # JSON list
    error_signatures: Mapped[str] = mapped_column(Text, default="[]")  # JSON list of substrings
    severity_hint: Mapped[str] = mapped_column(String(16), default=Severity.MAJOR.value)
    category: Mapped[str] = mapped_column(String(64), default="general")
    steps: Mapped[str] = mapped_column(Text)  # JSON list of step strings
    sap_notes: Mapped[str] = mapped_column(Text, default="")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class RcaReport(Base):
    __tablename__ = "rca_reports"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_uuid)
    incident_id: Mapped[str] = mapped_column(String(32), ForeignKey("incidents.id", ondelete="CASCADE"), unique=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    inference_method: Mapped[InferenceMethod] = mapped_column(Enum(InferenceMethod), default=InferenceMethod.DETERMINISTIC_FALLBACK)
    classification: Mapped[str] = mapped_column(String(128))
    root_cause_summary: Mapped[str] = mapped_column(Text)
    supporting_evidence: Mapped[str] = mapped_column(Text, default="[]")  # JSON list
    confidence: Mapped[float] = mapped_column(default=0.0)
    troubleshooting_steps: Mapped[str] = mapped_column(Text, default="[]")  # JSON list
    recommended_remediation: Mapped[str] = mapped_column(Text, default="")
    runbook_codes: Mapped[str] = mapped_column(Text, default="[]")  # JSON list
    raw_model_output: Mapped[str | None] = mapped_column(Text, nullable=True)


class RemediationAction(Base):
    """Allow-listed remediation actions only. Never arbitrary shell/Docker commands."""

    __tablename__ = "remediation_actions"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_uuid)
    incident_id: Mapped[str] = mapped_column(String(32), ForeignKey("incidents.id", ondelete="CASCADE"), index=True)
    action: Mapped[str] = mapped_column(String(64), index=True)  # allow-list key
    requested_by: Mapped[str] = mapped_column(String(64))
    approved_by: Mapped[str | None] = mapped_column(String(64), nullable=True)
    requires_approval: Mapped[bool] = mapped_column(Boolean, default=True)
    status: Mapped[str] = mapped_column(String(16), default="PENDING")  # PENDING/APPROVED/EXECUTED/FAILED/REJECTED
    before_state: Mapped[str] = mapped_column(Text, default="{}")
    after_state: Mapped[str] = mapped_column(Text, default="{}")
    result_detail: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    executed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    actor: Mapped[str] = mapped_column(String(64), index=True)
    action: Mapped[str] = mapped_column(String(128), index=True)
    target: Mapped[str] = mapped_column(String(128), default="")
    outcome: Mapped[str] = mapped_column(String(16), default="SUCCESS")  # SUCCESS/DENIED/ERROR
    detail: Mapped[str] = mapped_column(Text, default="{}")
