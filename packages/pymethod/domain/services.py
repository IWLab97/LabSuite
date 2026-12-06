"""Domain services for monitoring and compliance."""

from __future__ import annotations

from copy import deepcopy
from datetime import date, datetime, timedelta, timezone
from uuid import uuid4

from pycommon.workflow import DocumentControlService as SharedDocumentControl
from pycommon.workflow import DocumentStatus
from pymethod.domain.models import (
    ChangeKind,
    Method,
    MethodStatus,
    MonitoringItem,
    MonitoringItemStatus,
)


class DocumentControlService(SharedDocumentControl):
    """Method document control: shared workflow + Rev x.y clone."""

    def ensure_editable(self, method: Method, *, label: str = "Record") -> None:
        if not self.is_editable(method):
            raise ValueError(
                f"Method {method.code} Rev {method.revision_label} is "
                f"{method.document_status.value} and cannot be edited"
            )

    def next_revision_numbers(
        self, method: Method, change_kind: ChangeKind
    ) -> tuple[int, int]:
        if change_kind is ChangeKind.EDITORIAL:
            return method.rev_major, method.rev_minor + 1
        return method.rev_major + 1, 0

    def create_revision(
        self,
        source: Method,
        *,
        change_kind: ChangeKind,
        reason: str,
        username: str,
    ) -> Method:
        cleaned = reason.strip()
        if not cleaned:
            raise ValueError("Change reason is required for a new revision")

        major, minor = self.next_revision_numbers(source, change_kind)
        self.mark_superseded(source)

        clone = deepcopy(source)
        clone.id = str(uuid4())
        clone.code = source.code
        clone.rev_major = major
        clone.rev_minor = minor
        clone.document_status = DocumentStatus.DRAFT
        clone.change_kind = change_kind
        clone.change_reason = cleaned
        clone.submitted_by = ""
        clone.approvals = []
        clone.created_at = datetime.now(timezone.utc)
        clone.updated_at = clone.created_at
        self._reassign_child_ids(clone)
        _ = username  # reserved for audit in use cases
        return clone

    @staticmethod
    def _reassign_child_ids(method: Method) -> None:
        for collection_name in (
            "procedure_steps",
            "instruments",
            "operator_competences",
            "environment_requirements",
            "validation_parameters",
            "uncertainty_components",
            "reference_materials",
            "qc_activities",
            "interlaboratory_comparisons",
            "monitoring_requirements",
            "accreditation_checks",
        ):
            for item in getattr(method, collection_name):
                item.id = str(uuid4())


class MonitoringService:
    """Derive monitoring items and status from method aggregate data."""

    def __init__(self, *, due_soon_days: int = 30, today: date | None = None) -> None:
        self._due_soon_days = due_soon_days
        self._today = today or date.today()

    def evaluate(self, method: Method) -> list[MonitoringItem]:
        items: list[MonitoringItem] = []

        for instrument in method.instruments:
            if instrument.calibration_due is None:
                continue
            items.append(
                MonitoringItem(
                    source="instrument",
                    description=f"Calibration: {instrument.name}",
                    due_date=instrument.calibration_due,
                    status=self._status_for(instrument.calibration_due),
                )
            )

        for material in method.reference_materials:
            if material.expiry is None:
                continue
            items.append(
                MonitoringItem(
                    source="crm",
                    description=f"CRM expiry: {material.name}",
                    due_date=material.expiry,
                    status=self._status_for(material.expiry),
                )
            )

        for activity in method.qc_activities:
            if activity.next_due is None:
                continue
            items.append(
                MonitoringItem(
                    source="qc",
                    description=f"QC ({activity.kind.value}): {activity.description or activity.kind.value}",
                    due_date=activity.next_due,
                    status=self._status_for(activity.next_due),
                )
            )

        for ilc in method.interlaboratory_comparisons:
            # ILC without a future due: skip; use next participation via monitoring_requirements
            _ = ilc

        for requirement in method.monitoring_requirements:
            if requirement.due_date is None:
                continue
            items.append(
                MonitoringItem(
                    source="manual",
                    description=requirement.description,
                    due_date=requirement.due_date,
                    status=self._status_for(requirement.due_date),
                    evidence_notes=requirement.evidence_notes,
                )
            )

        return sorted(
            items,
            key=lambda item: (
                0 if item.status is MonitoringItemStatus.OVERDUE else
                1 if item.status is MonitoringItemStatus.DUE else 2,
                item.due_date or date.max,
                item.description,
            ),
        )

    def has_critical_overdue(self, method: Method) -> bool:
        return any(
            item.status is MonitoringItemStatus.OVERDUE
            for item in self.evaluate(method)
        )

    def apply_status_guard(self, method: Method) -> str | None:
        """Downgrade READY/ACCREDITED when critical items are overdue. Return audit detail or None."""
        if not self.has_critical_overdue(method):
            return None
        if method.status not in (
            MethodStatus.ACCREDITED,
            MethodStatus.READY_FOR_ACCREDITATION,
        ):
            return None
        previous = method.status.value
        method.status = MethodStatus.IN_PROGRESS
        return (
            f"Status set to IN_PROGRESS from {previous} due to overdue monitoring items"
        )

    def _status_for(self, due: date) -> MonitoringItemStatus:
        if due < self._today:
            return MonitoringItemStatus.OVERDUE
        if due <= self._today + timedelta(days=self._due_soon_days):
            return MonitoringItemStatus.DUE
        return MonitoringItemStatus.OK
