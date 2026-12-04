"""Pydantic request/response schemas. All incoming payloads are validated here."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

AUTHENTICITY_VALUES = (
    "GENUINE_LOCAL_INFRA",
    "GENUINE_SAP_CLOUD_CONNECTOR",
    "GENUINE_SAP_BTP",
    "SIMULATED_SAP_ERP_WORKLOAD",
)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    role: str
    username: str


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=256)


class IngestEvent(BaseModel):
    """Schema for log events pushed by the simulator or local collectors."""

    source_service: str = Field(min_length=1, max_length=128)
    source_host: str | None = Field(default=None, max_length=128)
    severity: Literal["INFO", "WARNING", "MAJOR", "CRITICAL"] = "WARNING"
    authenticity: Literal[
        "GENUINE_LOCAL_INFRA",
        "GENUINE_SAP_CLOUD_CONNECTOR",
        "GENUINE_SAP_BTP",
        "SIMULATED_SAP_ERP_WORKLOAD",
    ]
    transaction_code: str | None = Field(default=None, max_length=16)
    error_code: str | None = Field(default=None, max_length=128)
    message: str = Field(min_length=1, max_length=8000)
    payload: dict[str, Any] = Field(default_factory=dict)

    @field_validator("message", "error_code", "transaction_code", "source_service")
    @classmethod
    def _no_control_chars(cls, v: str | None) -> str | None:
        # Log text is untrusted input: strip C0 control chars (except \n \t).
        if v is None:
            return v
        return "".join(ch for ch in v if ch in "\n\t" or ord(ch) >= 32)


class IngestResponse(BaseModel):
    event_id: str
    incident_id: str | None
    classified: bool
    severity: str
    error_code: str | None
    runbook_codes: list[str]


class RemediateRequest(BaseModel):
    action: Literal[
        "RESET_SIMULATOR",
        "RESTART_SIMULATOR",
        "VERIFY_DB",
        "RECHECK_HEALTH",
        "CLOSE_INCIDENT",
    ]
    approve: bool = False
    note: str = Field(default="", max_length=1000)


class DemoScenarioRequest(BaseModel):
    scenario_id: str = Field(min_length=1, max_length=64)
    target: str | None = Field(default=None, max_length=128)


class ApiError(BaseModel):
    detail: str
    code: str = "ERROR"


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    time: datetime
    database: str
    ai: dict[str, Any]
