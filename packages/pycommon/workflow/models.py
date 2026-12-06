"""Shared document-control value objects."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Protocol, runtime_checkable
from uuid import uuid4


class DocumentStatus(str, Enum):
    DRAFT = "DRAFT"
    IN_REVIEW = "IN_REVIEW"
    APPROVED = "APPROVED"
    SUPERSEDED = "SUPERSEDED"
    OBSOLETE = "OBSOLETE"


class ApprovalRole(str, Enum):
    REVIEWER = "REVIEWER"
    APPROVER = "APPROVER"


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(slots=True)
class Approval:
    role: ApprovalRole
    username: str
    comment: str = ""
    id: str = field(default_factory=lambda: str(uuid4()))
    decided_at: datetime = field(default_factory=_utc_now)


@runtime_checkable
class ControlledRecord(Protocol):
    document_status: DocumentStatus
    submitted_by: str
    change_reason: str
    approvals: list[Approval]
    updated_at: datetime
