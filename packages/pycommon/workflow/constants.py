"""Status sets for document control."""

from __future__ import annotations

from pycommon.workflow.models import DocumentStatus

EDITABLE_STATUSES = frozenset({DocumentStatus.DRAFT, DocumentStatus.IN_REVIEW})
LOCKED_STATUSES = frozenset(
    {DocumentStatus.APPROVED, DocumentStatus.SUPERSEDED, DocumentStatus.OBSOLETE}
)
