"""Deterministic cleanup policy for completed legal-tech records."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from enum import Enum

from pydantic import BaseModel, Field, field_validator


class RecordKind(str, Enum):
    MATTER_INTAKE = "matter_intake"
    SIGNED_DOCUMENT_DELIVERY = "signed_document_delivery"
    DEADLINE_FOLLOW_UP = "deadline_follow_up"


class LegalRecord(BaseModel):
    record_id: str = Field(min_length=1)
    kind: RecordKind
    updated_at: datetime
    workflow_complete: bool

    @field_validator("updated_at")
    @classmethod
    def require_updated_at_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("updated_at must include a timezone")
        return value.astimezone(timezone.utc)


class SweepRequest(BaseModel):
    records: list[LegalRecord]
    retention_days: int = Field(default=90, ge=1)
    as_of: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @field_validator("as_of")
    @classmethod
    def require_as_of_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("as_of must include a timezone")
        return value.astimezone(timezone.utc)


class CleanupCandidate(BaseModel):
    record_id: str
    kind: RecordKind
    reason: str


class SweepResult(BaseModel):
    scanned: int
    candidates: list[CleanupCandidate]


def select_cleanup_candidates(request: SweepRequest) -> SweepResult:
    cutoff = request.as_of - timedelta(days=request.retention_days)
    candidates = [
        CleanupCandidate(
            record_id=record.record_id,
            kind=record.kind,
            reason="workflow complete and retention window elapsed",
        )
        for record in request.records
        if record.workflow_complete and record.updated_at <= cutoff
    ]
    return SweepResult(scanned=len(request.records), candidates=candidates)
