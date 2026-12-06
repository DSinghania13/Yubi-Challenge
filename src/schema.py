from __future__ import annotations

from enum import Enum
from typing import Literal
from pydantic import BaseModel, Field


class CallStage(str, Enum):
    GREETING = "GREETING"
    CONSENT_DISCLOSURE = "CONSENT_DISCLOSURE"
    IDENTITY_VERIFICATION = "IDENTITY_VERIFICATION"
    ASSISTANCE = "ASSISTANCE"
    CLOSING = "CLOSING"


class Speaker(str, Enum):
    AGENT = "AGENT"
    USER = "USER"


class CallTurn(BaseModel):
    turn_id: int = Field(ge=0)
    timestamp_ms: int = Field(ge=0)
    speaker: Speaker
    stage: CallStage
    text: str


class CallSession(BaseModel):
    call_id: str
    turns: list[CallTurn]


class Violation(BaseModel):
    code: str
    severity: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    turn_id: int | None = None
    reason: str


class AuditReport(BaseModel):
    call_id: str
    passed: bool
    violations: list[Violation]
    latency_ms: float
