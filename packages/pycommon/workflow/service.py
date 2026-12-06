"""Document workflow: Draft → In Review → Approved → Superseded/Obsolete."""

from __future__ import annotations

from datetime import datetime, timezone

from pycommon.workflow.constants import EDITABLE_STATUSES, LOCKED_STATUSES
from pycommon.workflow.models import Approval, ApprovalRole, ControlledRecord, DocumentStatus


class DocumentControlService:
    """Formal approval workflow for controlled records."""

    EDITABLE_STATUSES = EDITABLE_STATUSES
    LOCKED_STATUSES = LOCKED_STATUSES

    def is_editable(self, record: ControlledRecord) -> bool:
        return record.document_status in EDITABLE_STATUSES

    def ensure_editable(self, record: ControlledRecord, *, label: str = "Record") -> None:
        if not self.is_editable(record):
            raise ValueError(
                f"{label} is {record.document_status.value} and cannot be edited"
            )

    def submit_for_review(
        self, record: ControlledRecord, *, username: str, reason: str
    ) -> None:
        if record.document_status is not DocumentStatus.DRAFT:
            raise ValueError("Only DRAFT records can be submitted for review")
        cleaned = reason.strip()
        if not cleaned:
            raise ValueError("Change reason is required to submit for review")
        record.change_reason = cleaned
        record.submitted_by = username.strip() or username
        record.document_status = DocumentStatus.IN_REVIEW
        record.updated_at = datetime.now(timezone.utc)

    def reject_to_draft(
        self, record: ControlledRecord, *, username: str, comment: str = ""
    ) -> None:
        if record.document_status is not DocumentStatus.IN_REVIEW:
            raise ValueError("Only records IN_REVIEW can be rejected to draft")
        record.document_status = DocumentStatus.DRAFT
        record.approvals.append(
            Approval(
                role=ApprovalRole.REVIEWER,
                username=username.strip() or username,
                comment=comment.strip() or "Rejected to draft",
            )
        )
        record.updated_at = datetime.now(timezone.utc)

    def approve(
        self, record: ControlledRecord, *, username: str, comment: str = ""
    ) -> None:
        if record.document_status is not DocumentStatus.IN_REVIEW:
            raise ValueError("Only records IN_REVIEW can be approved")
        cleaned_user = username.strip() or username
        if record.submitted_by and cleaned_user == record.submitted_by:
            raise ValueError("Approver must be different from the submitter")
        record.approvals.append(
            Approval(
                role=ApprovalRole.APPROVER,
                username=cleaned_user,
                comment=comment.strip(),
            )
        )
        record.document_status = DocumentStatus.APPROVED
        record.updated_at = datetime.now(timezone.utc)

    def obsolete(
        self, record: ControlledRecord, *, username: str, reason: str = ""
    ) -> None:
        if record.document_status is not DocumentStatus.APPROVED:
            raise ValueError("Only APPROVED records can be made obsolete")
        cleaned = reason.strip()
        if cleaned:
            record.change_reason = cleaned
        record.document_status = DocumentStatus.OBSOLETE
        record.approvals.append(
            Approval(
                role=ApprovalRole.APPROVER,
                username=username.strip() or username,
                comment=cleaned or "Marked obsolete",
            )
        )
        record.updated_at = datetime.now(timezone.utc)

    def mark_superseded(self, record: ControlledRecord) -> None:
        if record.document_status is not DocumentStatus.APPROVED:
            raise ValueError("Only APPROVED records can be superseded")
        record.document_status = DocumentStatus.SUPERSEDED
        record.updated_at = datetime.now(timezone.utc)
