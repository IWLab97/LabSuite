"""Domain services for monitoring, confirmation, and OOS guards."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Protocol
from uuid import uuid4

from pymetro.domain.models import (
    ConfirmationResult,
    Equipment,
    EquipmentStatus,
    MetrologicalConfirmation,
    MonitoringItem,
    MonitoringItemStatus,
    OutOfServiceEvent,
)


class MethodImpactDiscoverer(Protocol):
    def attach(self, event: OutOfServiceEvent, equipment: Equipment) -> None:
        """Attach discovered method impacts to an OOS event."""


class _NoOpMethodImpactDiscoverer:
    def attach(self, event: OutOfServiceEvent, equipment: Equipment) -> None:
        return None


def parse_numeric(value: str) -> float | None:
    text = value.strip().replace(",", ".")
    if not text:
        return None
    cleaned = []
    started = False
    for ch in text:
        if ch.isdigit() or ch == "." or (ch in "+-" and not started):
            cleaned.append(ch)
            started = True
        elif started:
            break
    if not cleaned or cleaned in (["+"], ["-"], ["."], ["+", "."], ["-", "."]):
        return None
    try:
        return float("".join(cleaned))
    except ValueError:
        return None


class ConfirmationService:
    """Evaluate metrological confirmation against |E|+U <= MPE when numeric."""

    def evaluate(self, confirmation: MetrologicalConfirmation) -> ConfirmationResult:
        error = parse_numeric(confirmation.measured_error)
        uncertainty = parse_numeric(confirmation.uncertainty)
        mpe = parse_numeric(confirmation.mpe_limit)
        if error is None or uncertainty is None or mpe is None:
            return confirmation.result
        if abs(error) + uncertainty <= mpe:
            return ConfirmationResult.CONFORMING
        return ConfirmationResult.NON_CONFORMING

    def apply_evaluation(self, confirmation: MetrologicalConfirmation) -> MetrologicalConfirmation:
        confirmation.result = self.evaluate(confirmation)
        return confirmation


class MonitoringService:
    """Derive monitoring items and status from equipment due dates."""

    def __init__(
        self,
        *,
        due_soon_days: int = 30,
        today: date | None = None,
        impact_discoverer: MethodImpactDiscoverer | None = None,
    ) -> None:
        self._due_soon_days = due_soon_days
        self._today = today or date.today()
        self._impact_discoverer = impact_discoverer or _NoOpMethodImpactDiscoverer()

    def evaluate(self, equipment: Equipment) -> list[MonitoringItem]:
        items: list[MonitoringItem] = []
        if equipment.calibration_due is not None:
            items.append(
                MonitoringItem(
                    source="calibration",
                    description=f"Calibration: {equipment.name}",
                    due_date=equipment.calibration_due,
                    status=self._status_for(equipment.calibration_due),
                )
            )
        if equipment.next_maintenance_due is not None:
            items.append(
                MonitoringItem(
                    source="maintenance",
                    description=f"Maintenance: {equipment.name}",
                    due_date=equipment.next_maintenance_due,
                    status=self._status_for(equipment.next_maintenance_due),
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

    def has_critical_overdue(self, equipment: Equipment) -> bool:
        return any(
            item.status is MonitoringItemStatus.OVERDUE and item.source == "calibration"
            for item in self.evaluate(equipment)
        )

    def overall_status(self, equipment: Equipment) -> MonitoringItemStatus:
        items = self.evaluate(equipment)
        if not items:
            return MonitoringItemStatus.OK
        if any(item.status is MonitoringItemStatus.OVERDUE for item in items):
            return MonitoringItemStatus.OVERDUE
        if any(item.status is MonitoringItemStatus.DUE for item in items):
            return MonitoringItemStatus.DUE
        return MonitoringItemStatus.OK

    def apply_overdue_oos_guard(self, equipment: Equipment) -> str | None:
        """If calibration overdue and IN_SERVICE, set OOS and append event. Return audit detail."""
        if not self.has_critical_overdue(equipment):
            return None
        if equipment.status is not EquipmentStatus.IN_SERVICE:
            return None
        previous = equipment.status.value
        equipment.status = EquipmentStatus.OUT_OF_SERVICE
        event = OutOfServiceEvent(
            id=str(uuid4()),
            reason="Calibration overdue — automatic isolation",
            isolated_on=self._today,
            label_applied=True,
            software_blocked=True,
            impact_assessment=(
                "Automatic OOS due to overdue calibration. "
                "Review prior results for validity impact (ISO/IEC 17025 §6.4.9)."
            ),
        )
        self._impact_discoverer.attach(event, equipment)
        equipment.oos_events.append(event)
        return f"Status {previous} → OUT_OF_SERVICE (calibration overdue)"

    def _status_for(self, due: date) -> MonitoringItemStatus:
        if due < self._today:
            return MonitoringItemStatus.OVERDUE
        if due <= self._today + timedelta(days=self._due_soon_days):
            return MonitoringItemStatus.DUE
        return MonitoringItemStatus.OK
