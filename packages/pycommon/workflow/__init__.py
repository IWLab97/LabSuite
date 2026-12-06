"""Shared document control workflow (Draft → In Review → Approved → …)."""

from pycommon.workflow.constants import EDITABLE_STATUSES, LOCKED_STATUSES
from pycommon.workflow.models import Approval, ApprovalRole, DocumentStatus
from pycommon.workflow.service import DocumentControlService

__all__ = [
    "EDITABLE_STATUSES",
    "LOCKED_STATUSES",
    "Approval",
    "ApprovalRole",
    "DocumentControlService",
    "DocumentStatus",
]
