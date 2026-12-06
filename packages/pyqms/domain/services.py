"""Domain services for document control, CAPA rules, numbering and monitoring."""

from __future__ import annotations

from datetime import date, timedelta

from pyqms.domain.models import (
    ActionStatus,
    Capa,
    CapaStatus,
    ChangeStatus,
    ComplaintStatus,
    ControlledDocument,
    DocumentStatus,
    DueItem,
    EventStatus,
    MonitoringItemStatus,
    QualityEvent,
    QmsSnapshot,
    ReviewStatus,
    RiskStatus,
)


class DocumentControlService:
    def submit_for_review(self, document: ControlledDocument) -> None:
        if document.document_status not in (
            DocumentStatus.DRAFT,
            DocumentStatus.IN_REVIEW,
        ):
            raise ValueError("Only draft documents can be submitted for review")
        document.document_status = DocumentStatus.IN_REVIEW

    def approve(self, document: ControlledDocument) -> None:
        if document.document_status is not DocumentStatus.IN_REVIEW:
            raise ValueError("Only documents in review can be approved")
        document.document_status = DocumentStatus.APPROVED
        if document.effective_date is None:
            document.effective_date = date.today()

    def reject(self, document: ControlledDocument) -> None:
        if document.document_status is not DocumentStatus.IN_REVIEW:
            raise ValueError("Only documents in review can be rejected")
        document.document_status = DocumentStatus.DRAFT

    def obsolete(self, document: ControlledDocument) -> None:
        document.document_status = DocumentStatus.OBSOLETE


class CapaService:
    """Rules linking nonconformities/deviations to CAPA closure."""

    def can_close_event(self, event: QualityEvent, capas: list[Capa]) -> bool:
        if not event.requires_capa:
            return True
        linked = [
            c
            for c in capas
            if c.linked_event_id == event.id or c.id == event.capa_id
        ]
        if not linked and event.capa_id:
            return False
        if event.requires_capa and not linked:
            return False
        return all(c.status is CapaStatus.CLOSED for c in linked)

    def close_event(self, event: QualityEvent, capas: list[Capa]) -> None:
        if not self.can_close_event(event, capas):
            raise ValueError("Event requires a closed CAPA before closure")
        event.status = EventStatus.CLOSED
        event.closed_on = date.today()

    def sync_event_capa_link(self, event: QualityEvent, capas: list[Capa]) -> None:
        linked = [c for c in capas if c.linked_event_id == event.id]
        if linked and event.status is EventStatus.OPEN:
            event.status = EventStatus.CAPA_LINKED
            if not event.capa_id:
                event.capa_id = linked[0].id


class NumberingService:
    PREFIXES = {
        "document": "DOC",
        "event_nc": "NC",
        "event_dev": "DEV",
        "capa": "CAPA",
        "change": "CHG",
        "complaint": "CPL",
        "audit": "AUD",
        "review": "MR",
        "indicator": "KPI",
        "risk": "RO",
    }

    def next_number(self, kind: str, existing: list[str]) -> str:
        prefix = self.PREFIXES.get(kind, "QMS")
        max_n = 0
        for value in existing:
            text = (value or "").strip().upper()
            if not text.startswith(prefix + "-"):
                continue
            tail = text.split("-", 1)[-1]
            if tail.isdigit():
                max_n = max(max_n, int(tail))
        return f"{prefix}-{max_n + 1:03d}"


class MonitoringService:
    def __init__(self, *, due_soon_days: int = 30, today: date | None = None) -> None:
        self._due_soon_days = due_soon_days
        self._today = today or date.today()

    def evaluate(self, snapshot: QmsSnapshot) -> list[DueItem]:
        items: list[DueItem] = []
        for doc in snapshot.documents:
            if doc.review_due and doc.document_status is not DocumentStatus.OBSOLETE:
                items.append(
                    self._item(
                        "document_review",
                        "controlled_document",
                        doc.id,
                        f"Document review: {doc.number or doc.title}",
                        doc.review_due,
                    )
                )
        for capa in snapshot.capas:
            if capa.due_date and capa.status not in (
                CapaStatus.CLOSED,
                CapaStatus.CANCELLED,
            ):
                items.append(
                    self._item(
                        "capa_due",
                        "capa",
                        capa.id,
                        f"CAPA due: {capa.number or capa.title}",
                        capa.due_date,
                    )
                )
            if (
                capa.effectiveness_check_due
                and capa.status is CapaStatus.PENDING_EFFECTIVENESS
            ):
                items.append(
                    self._item(
                        "capa_effectiveness",
                        "capa",
                        capa.id,
                        f"CAPA effectiveness: {capa.number or capa.title}",
                        capa.effectiveness_check_due,
                    )
                )
            for action in capa.actions:
                if action.due_date and action.status not in (
                    ActionStatus.DONE,
                    ActionStatus.CANCELLED,
                ):
                    items.append(
                        self._item(
                            "capa_action",
                            "capa",
                            capa.id,
                            f"CAPA action: {action.description[:60]}",
                            action.due_date,
                        )
                    )
        for change in snapshot.changes:
            if change.due_date and change.status not in (
                ChangeStatus.CLOSED,
                ChangeStatus.REJECTED,
            ):
                items.append(
                    self._item(
                        "change_due",
                        "change_request",
                        change.id,
                        f"Change due: {change.number or change.title}",
                        change.due_date,
                    )
                )
        for complaint in snapshot.complaints:
            if complaint.due_date and complaint.status is not ComplaintStatus.CLOSED:
                items.append(
                    self._item(
                        "complaint_due",
                        "complaint",
                        complaint.id,
                        f"Complaint: {complaint.number or complaint.title}",
                        complaint.due_date,
                    )
                )
        for audit in snapshot.audits:
            if audit.planned_on and audit.status.value in ("PLANNED", "IN_PROGRESS"):
                items.append(
                    self._item(
                        "audit_planned",
                        "audit_record",
                        audit.id,
                        f"Audit: {audit.number or audit.title}",
                        audit.planned_on,
                    )
                )
        for review in snapshot.reviews:
            if review.actions_due and review.status is not ReviewStatus.CLOSED:
                items.append(
                    self._item(
                        "review_actions",
                        "management_review",
                        review.id,
                        f"Management review actions: {review.number or review.title}",
                        review.actions_due,
                    )
                )
        for indicator in snapshot.indicators:
            if indicator.next_due:
                items.append(
                    self._item(
                        "indicator_due",
                        "quality_indicator",
                        indicator.id,
                        f"Indicator: {indicator.number or indicator.name}",
                        indicator.next_due,
                    )
                )
        for risk in snapshot.risks:
            if risk.review_due and risk.status is not RiskStatus.CLOSED:
                items.append(
                    self._item(
                        "risk_review",
                        "risk_opportunity",
                        risk.id,
                        f"{risk.kind.value}: {risk.number or risk.title}",
                        risk.review_due,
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

    def open_counts(self, snapshot: QmsSnapshot) -> dict[str, int]:
        return {
            "documents_draft": sum(
                1
                for d in snapshot.documents
                if d.document_status in (DocumentStatus.DRAFT, DocumentStatus.IN_REVIEW)
            ),
            "events_open": sum(
                1 for e in snapshot.events if e.status is not EventStatus.CLOSED
            ),
            "capas_open": sum(
                1
                for c in snapshot.capas
                if c.status not in (CapaStatus.CLOSED, CapaStatus.CANCELLED)
            ),
            "changes_open": sum(
                1
                for c in snapshot.changes
                if c.status not in (ChangeStatus.CLOSED, ChangeStatus.REJECTED)
            ),
            "complaints_open": sum(
                1 for c in snapshot.complaints if c.status is not ComplaintStatus.CLOSED
            ),
            "audits_open": sum(
                1 for a in snapshot.audits if a.status.value != "CLOSED"
            ),
            "risks_open": sum(
                1 for r in snapshot.risks if r.status is not RiskStatus.CLOSED
            ),
        }

    def _item(
        self,
        source: str,
        entity_type: str,
        entity_id: str,
        description: str,
        due: date,
    ) -> DueItem:
        return DueItem(
            source=source,
            entity_type=entity_type,
            entity_id=entity_id,
            description=description,
            due_date=due,
            status=self._status_for(due),
        )

    def _status_for(self, due: date) -> MonitoringItemStatus:
        if due < self._today:
            return MonitoringItemStatus.OVERDUE
        if due <= self._today + timedelta(days=self._due_soon_days):
            return MonitoringItemStatus.DUE
        return MonitoringItemStatus.OK
