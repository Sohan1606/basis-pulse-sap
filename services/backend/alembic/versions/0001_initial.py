"""Initial schema for BasisPulse AI."""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("username", sa.String(64), nullable=False, unique=True),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("hashed_password", sa.String(255), nullable=False),
        sa.Column("role", sa.Enum("ADMIN", "OPERATOR", "VIEWER", name="role"), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, default=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_users_username", "users", ["username"], unique=True)

    op.create_table(
        "incidents",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("title", sa.String(512), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, default=""),
        sa.Column("authenticity", sa.Enum("GENUINE_LOCAL_INFRA", "GENUINE_SAP_CLOUD_CONNECTOR", "GENUINE_SAP_BTP", "SIMULATED_SAP_ERP_WORKLOAD", name="authenticity"), nullable=False),
        sa.Column("source_service", sa.String(128), nullable=False),
        sa.Column("transaction_code", sa.String(16), nullable=True),
        sa.Column("error_code", sa.String(128), nullable=True),
        sa.Column("severity", sa.Enum("INFO", "WARNING", "MAJOR", "CRITICAL", name="severity"), nullable=False),
        sa.Column("status", sa.Enum("OPEN", "ANALYZING", "ANALYZED", "REMEDIATING", "RESOLVED", "CLOSED", name="incidentstatus"), nullable=False),
        sa.Column("correlated_incident_ids", sa.Text(), nullable=False, default="[]"),
    )
    op.create_index("ix_incidents_created_at", "incidents", ["created_at"])
    op.create_index("ix_incidents_error_code", "incidents", ["error_code"])
    op.create_index("ix_incidents_severity", "incidents", ["severity"])

    op.create_table(
        "log_events",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source_service", sa.String(128), nullable=False),
        sa.Column("source_host", sa.String(128), nullable=True),
        sa.Column("severity", sa.String(16), nullable=False),
        sa.Column("authenticity", sa.Enum("GENUINE_LOCAL_INFRA", "GENUINE_SAP_CLOUD_CONNECTOR", "GENUINE_SAP_BTP", "SIMULATED_SAP_ERP_WORKLOAD", name="authenticity"), nullable=False),
        sa.Column("transaction_code", sa.String(16), nullable=True),
        sa.Column("error_code", sa.String(128), nullable=True),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("raw_payload", sa.Text(), nullable=False, default="{}"),
        sa.Column("incident_id", sa.String(32), sa.ForeignKey("incidents.id", ondelete="SET NULL"), nullable=True),
    )
    op.create_index("ix_log_events_received_at", "log_events", ["received_at"])
    op.create_index("ix_log_events_source_service", "log_events", ["source_service"])
    op.create_index("ix_log_events_incident_id", "log_events", ["incident_id"])
    op.create_index("ix_log_events_error_code", "log_events", ["error_code"])

    op.create_table(
        "runbooks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(64), nullable=False, unique=True),
        sa.Column("title", sa.String(512), nullable=False),
        sa.Column("transaction_codes", sa.Text(), nullable=False, default="[]"),
        sa.Column("error_signatures", sa.Text(), nullable=False, default="[]"),
        sa.Column("severity_hint", sa.String(16), nullable=False),
        sa.Column("category", sa.String(64), nullable=False, default="general"),
        sa.Column("steps", sa.Text(), nullable=False),
        sa.Column("sap_notes", sa.Text(), nullable=False, default=""),
        sa.Column("is_active", sa.Boolean(), nullable=False, default=True),
    )

    op.create_table(
        "rca_reports",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("incident_id", sa.String(32), sa.ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("inference_method", sa.Enum("OLLAMA_LOCAL", "DETERMINISTIC_FALLBACK", name="inferencemethod"), nullable=False),
        sa.Column("classification", sa.String(128), nullable=False),
        sa.Column("root_cause_summary", sa.Text(), nullable=False),
        sa.Column("supporting_evidence", sa.Text(), nullable=False, default="[]"),
        sa.Column("confidence", sa.Float(), nullable=False, default=0.0),
        sa.Column("troubleshooting_steps", sa.Text(), nullable=False, default="[]"),
        sa.Column("recommended_remediation", sa.Text(), nullable=False, default=""),
        sa.Column("runbook_codes", sa.Text(), nullable=False, default="[]"),
        sa.Column("raw_model_output", sa.Text(), nullable=True),
    )

    op.create_table(
        "remediation_actions",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("incident_id", sa.String(32), sa.ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("action", sa.String(64), nullable=False),
        sa.Column("requested_by", sa.String(64), nullable=False),
        sa.Column("approved_by", sa.String(64), nullable=True),
        sa.Column("requires_approval", sa.Boolean(), nullable=False, default=True),
        sa.Column("status", sa.String(16), nullable=False, default="PENDING"),
        sa.Column("before_state", sa.Text(), nullable=False, default="{}"),
        sa.Column("after_state", sa.Text(), nullable=False, default="{}"),
        sa.Column("result_detail", sa.Text(), nullable=False, default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("executed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_remediation_actions_incident_id", "remediation_actions", ["incident_id"])

    op.create_table(
        "audit_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("actor", sa.String(64), nullable=False),
        sa.Column("action", sa.String(128), nullable=False),
        sa.Column("target", sa.String(128), nullable=False, default=""),
        sa.Column("outcome", sa.String(16), nullable=False, default="SUCCESS"),
        sa.Column("detail", sa.Text(), nullable=False, default="{}"),
    )
    op.create_index("ix_audit_events_at", "audit_events", ["at"])
    op.create_index("ix_audit_events_actor", "audit_events", ["actor"])


def downgrade() -> None:
    op.drop_table("audit_events")
    op.drop_table("remediation_actions")
    op.drop_table("rca_reports")
    op.drop_table("runbooks")
    op.drop_table("log_events")
    op.drop_table("incidents")
    op.drop_table("users")
