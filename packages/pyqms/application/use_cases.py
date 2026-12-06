"""Application use cases for PyQMS."""

from __future__ import annotations

import getpass
from datetime import date
from pathlib import Path

from pyqms.domain.models import (
    AuditActionType,
    AuditEvent,
    AuditRecord,
    Capa,
    ChangeRequest,
    Complaint,
    ControlledDocument,
    EventKind,
    ManagementReview,
    QualityEvent,
    QualityIndicator,
    RiskOpportunity,
)
from pyqms.domain.exporters import QmsOverviewPdfExporter
from pyqms.domain.repositories import (
    AuditRecordRepository,
    AuditTrailRepository,
    CapaRepository,
    ChangeRepository,
    ComplaintRepository,
    DocumentRepository,
    EventRepository,
    IndicatorRepository,
    QmsRepository,
    QmsSnapshotPort,
    ReviewRepository,
    RiskRepository,
)
from pyqms.domain.services import (
    CapaService,
    DocumentControlService,
    MonitoringService,
    NumberingService,
)


def _user() -> str:
    return getpass.getuser()


def _audit(
    audit: AuditTrailRepository,
    entity_type: str,
    entity_id: str,
    detail: str,
    action: AuditActionType = AuditActionType.UPDATE,
) -> None:
    audit.add_audit_event(
        AuditEvent(
            entity_type=entity_type,
            entity_id=entity_id,
            detail=detail,
            username=_user(),
            action_type=action,
        )
    )


class GetSnapshotUseCase:
    def __init__(self, repository: QmsSnapshotPort) -> None:
        self._repository = repository

    def execute(self):
        return self._repository.snapshot()


class GetDueItemsUseCase:
    def __init__(
        self,
        repository: QmsSnapshotPort,
        monitoring: MonitoringService | None = None,
    ) -> None:
        self._repository = repository
        self._monitoring = monitoring or MonitoringService()

    def execute(self):
        return self._monitoring.evaluate(self._repository.snapshot())


class GetOpenCountsUseCase:
    def __init__(
        self,
        repository: QmsSnapshotPort,
        monitoring: MonitoringService | None = None,
    ) -> None:
        self._repository = repository
        self._monitoring = monitoring or MonitoringService()

    def execute(self) -> dict[str, int]:
        return self._monitoring.open_counts(self._repository.snapshot())


class ListAuditTrailUseCase:
    def __init__(self, repository: AuditTrailRepository) -> None:
        self._repository = repository

    def execute(self, entity_type: str | None = None, entity_id: str | None = None):
        return self._repository.list_audit_events(
            entity_type=entity_type, entity_id=entity_id
        )


# Documents
class SaveDocumentUseCase:
    def __init__(
        self,
        repository: QmsRepository,
        numbering: NumberingService | None = None,
    ) -> None:
        self._repository = repository
        self._numbering = numbering or NumberingService()

    def execute(self, document: ControlledDocument) -> ControlledDocument:
        title = document.title.strip()
        if not title:
            raise ValueError("Document title is required")
        document.title = title
        if not document.number.strip():
            document.number = self._numbering.next_number(
                "document", [d.number for d in self._repository.list_documents()]
            )
        is_new = self._repository.get_document(document.id) is None
        saved = self._repository.save_document(document)
        _audit(
            self._repository,
            "controlled_document",
            saved.id,
            f"{'Created' if is_new else 'Updated'} document {saved.number}",
            AuditActionType.CREATE if is_new else AuditActionType.UPDATE,
        )
        return saved


class DeleteDocumentUseCase:
    def __init__(self, repository: DocumentRepository) -> None:
        self._repository = repository

    def execute(self, entity_id: str) -> None:
        self._repository.delete_document(entity_id)


class DocumentWorkflowUseCase:
    def __init__(
        self,
        repository: QmsRepository,
        documents: DocumentControlService | None = None,
    ) -> None:
        self._repository = repository
        self._documents = documents or DocumentControlService()

    def submit(self, entity_id: str) -> ControlledDocument:
        doc = self._require(entity_id)
        self._documents.submit_for_review(doc)
        saved = self._repository.save_document(doc)
        _audit(
            self._repository,
            "controlled_document",
            saved.id,
            f"Submitted {saved.number}",
            AuditActionType.APPROVAL,
        )
        return saved

    def approve(self, entity_id: str) -> ControlledDocument:
        doc = self._require(entity_id)
        self._documents.approve(doc)
        saved = self._repository.save_document(doc)
        _audit(
            self._repository,
            "controlled_document",
            saved.id,
            f"Approved {saved.number}",
            AuditActionType.APPROVAL,
        )
        return saved

    def reject(self, entity_id: str) -> ControlledDocument:
        doc = self._require(entity_id)
        self._documents.reject(doc)
        saved = self._repository.save_document(doc)
        _audit(
            self._repository,
            "controlled_document",
            saved.id,
            f"Rejected {saved.number}",
            AuditActionType.APPROVAL,
        )
        return saved

    def obsolete(self, entity_id: str) -> ControlledDocument:
        doc = self._require(entity_id)
        self._documents.obsolete(doc)
        saved = self._repository.save_document(doc)
        _audit(
            self._repository,
            "controlled_document",
            saved.id,
            f"Obsoleted {saved.number}",
            AuditActionType.STATUS,
        )
        return saved

    def _require(self, entity_id: str) -> ControlledDocument:
        doc = self._repository.get_document(entity_id)
        if doc is None:
            raise KeyError(f"Document not found: {entity_id}")
        return doc


# Events
class SaveEventUseCase:
    def __init__(
        self,
        repository: QmsRepository,
        numbering: NumberingService | None = None,
        capa_service: CapaService | None = None,
    ) -> None:
        self._repository = repository
        self._numbering = numbering or NumberingService()
        self._capa = capa_service or CapaService()

    def execute(self, event: QualityEvent) -> QualityEvent:
        title = event.title.strip()
        if not title:
            raise ValueError("Event title is required")
        event.title = title
        if event.opened_on is None:
            event.opened_on = date.today()
        if not event.number.strip():
            kind = "event_nc" if event.kind is EventKind.NON_CONFORMITY else "event_dev"
            event.number = self._numbering.next_number(
                kind, [e.number for e in self._repository.list_events()]
            )
        self._capa.sync_event_capa_link(event, self._repository.list_capas())
        is_new = self._repository.get_event(event.id) is None
        saved = self._repository.save_event(event)
        _audit(
            self._repository,
            "quality_event",
            saved.id,
            f"{'Created' if is_new else 'Updated'} event {saved.number}",
            AuditActionType.CREATE if is_new else AuditActionType.UPDATE,
        )
        return saved


class CloseEventUseCase:
    def __init__(
        self,
        repository: QmsRepository,
        capa_service: CapaService | None = None,
    ) -> None:
        self._repository = repository
        self._capa = capa_service or CapaService()

    def execute(self, entity_id: str) -> QualityEvent:
        event = self._repository.get_event(entity_id)
        if event is None:
            raise KeyError(f"Event not found: {entity_id}")
        self._capa.close_event(event, self._repository.list_capas())
        saved = self._repository.save_event(event)
        _audit(
            self._repository,
            "quality_event",
            saved.id,
            f"Closed {saved.number}",
            AuditActionType.STATUS,
        )
        return saved


class DeleteEventUseCase:
    def __init__(self, repository: EventRepository) -> None:
        self._repository = repository

    def execute(self, entity_id: str) -> None:
        self._repository.delete_event(entity_id)


# Generic save helpers for remaining entities
class SaveCapaUseCase:
    def __init__(
        self, repository: QmsRepository, numbering: NumberingService | None = None
    ) -> None:
        self._repository = repository
        self._numbering = numbering or NumberingService()

    def execute(self, capa: Capa) -> Capa:
        if not capa.title.strip():
            raise ValueError("CAPA title is required")
        capa.title = capa.title.strip()
        if not capa.number.strip():
            capa.number = self._numbering.next_number(
                "capa", [c.number for c in self._repository.list_capas()]
            )
        is_new = self._repository.get_capa(capa.id) is None
        saved = self._repository.save_capa(capa)
        if capa.linked_event_id:
            event = self._repository.get_event(capa.linked_event_id)
            if event is not None:
                event.capa_id = saved.id
                CapaService().sync_event_capa_link(event, self._repository.list_capas())
                self._repository.save_event(event)
        _audit(
            self._repository,
            "capa",
            saved.id,
            f"{'Created' if is_new else 'Updated'} CAPA {saved.number}",
            AuditActionType.CREATE if is_new else AuditActionType.UPDATE,
        )
        return saved


class DeleteCapaUseCase:
    def __init__(self, repository: CapaRepository) -> None:
        self._repository = repository

    def execute(self, entity_id: str) -> None:
        self._repository.delete_capa(entity_id)


class SaveChangeUseCase:
    def __init__(
        self, repository: QmsRepository, numbering: NumberingService | None = None
    ) -> None:
        self._repository = repository
        self._numbering = numbering or NumberingService()

    def execute(self, change: ChangeRequest) -> ChangeRequest:
        if not change.title.strip():
            raise ValueError("Change title is required")
        change.title = change.title.strip()
        if not change.number.strip():
            change.number = self._numbering.next_number(
                "change", [c.number for c in self._repository.list_changes()]
            )
        is_new = self._repository.get_change(change.id) is None
        saved = self._repository.save_change(change)
        _audit(
            self._repository,
            "change_request",
            saved.id,
            f"{'Created' if is_new else 'Updated'} change {saved.number}",
            AuditActionType.CREATE if is_new else AuditActionType.UPDATE,
        )
        return saved


class DeleteChangeUseCase:
    def __init__(self, repository: ChangeRepository) -> None:
        self._repository = repository

    def execute(self, entity_id: str) -> None:
        self._repository.delete_change(entity_id)


class SaveComplaintUseCase:
    def __init__(
        self, repository: QmsRepository, numbering: NumberingService | None = None
    ) -> None:
        self._repository = repository
        self._numbering = numbering or NumberingService()

    def execute(self, complaint: Complaint) -> Complaint:
        if not complaint.title.strip():
            raise ValueError("Complaint title is required")
        complaint.title = complaint.title.strip()
        if not complaint.number.strip():
            complaint.number = self._numbering.next_number(
                "complaint", [c.number for c in self._repository.list_complaints()]
            )
        is_new = self._repository.get_complaint(complaint.id) is None
        saved = self._repository.save_complaint(complaint)
        _audit(
            self._repository,
            "complaint",
            saved.id,
            f"{'Created' if is_new else 'Updated'} complaint {saved.number}",
            AuditActionType.CREATE if is_new else AuditActionType.UPDATE,
        )
        return saved


class DeleteComplaintUseCase:
    def __init__(self, repository: ComplaintRepository) -> None:
        self._repository = repository

    def execute(self, entity_id: str) -> None:
        self._repository.delete_complaint(entity_id)


class SaveAuditUseCase:
    def __init__(
        self, repository: QmsRepository, numbering: NumberingService | None = None
    ) -> None:
        self._repository = repository
        self._numbering = numbering or NumberingService()

    def execute(self, audit: AuditRecord) -> AuditRecord:
        if not audit.title.strip():
            raise ValueError("Audit title is required")
        audit.title = audit.title.strip()
        if not audit.number.strip():
            audit.number = self._numbering.next_number(
                "audit", [a.number for a in self._repository.list_audits()]
            )
        is_new = self._repository.get_audit(audit.id) is None
        saved = self._repository.save_audit(audit)
        _audit(
            self._repository,
            "audit_record",
            saved.id,
            f"{'Created' if is_new else 'Updated'} audit {saved.number}",
            AuditActionType.CREATE if is_new else AuditActionType.UPDATE,
        )
        return saved


class DeleteAuditUseCase:
    def __init__(self, repository: AuditRecordRepository) -> None:
        self._repository = repository

    def execute(self, entity_id: str) -> None:
        self._repository.delete_audit(entity_id)


class SaveReviewUseCase:
    def __init__(
        self, repository: QmsRepository, numbering: NumberingService | None = None
    ) -> None:
        self._repository = repository
        self._numbering = numbering or NumberingService()

    def execute(self, review: ManagementReview) -> ManagementReview:
        if not review.title.strip():
            raise ValueError("Review title is required")
        review.title = review.title.strip()
        if not review.number.strip():
            review.number = self._numbering.next_number(
                "review", [r.number for r in self._repository.list_reviews()]
            )
        is_new = self._repository.get_review(review.id) is None
        saved = self._repository.save_review(review)
        _audit(
            self._repository,
            "management_review",
            saved.id,
            f"{'Created' if is_new else 'Updated'} review {saved.number}",
            AuditActionType.CREATE if is_new else AuditActionType.UPDATE,
        )
        return saved


class DeleteReviewUseCase:
    def __init__(self, repository: ReviewRepository) -> None:
        self._repository = repository

    def execute(self, entity_id: str) -> None:
        self._repository.delete_review(entity_id)


class SaveIndicatorUseCase:
    def __init__(
        self, repository: QmsRepository, numbering: NumberingService | None = None
    ) -> None:
        self._repository = repository
        self._numbering = numbering or NumberingService()

    def execute(self, indicator: QualityIndicator) -> QualityIndicator:
        if not indicator.name.strip():
            raise ValueError("Indicator name is required")
        indicator.name = indicator.name.strip()
        if not indicator.number.strip():
            indicator.number = self._numbering.next_number(
                "indicator", [i.number for i in self._repository.list_indicators()]
            )
        is_new = self._repository.get_indicator(indicator.id) is None
        saved = self._repository.save_indicator(indicator)
        _audit(
            self._repository,
            "quality_indicator",
            saved.id,
            f"{'Created' if is_new else 'Updated'} indicator {saved.number}",
            AuditActionType.CREATE if is_new else AuditActionType.UPDATE,
        )
        return saved


class DeleteIndicatorUseCase:
    def __init__(self, repository: IndicatorRepository) -> None:
        self._repository = repository

    def execute(self, entity_id: str) -> None:
        self._repository.delete_indicator(entity_id)


class SaveRiskUseCase:
    def __init__(
        self, repository: QmsRepository, numbering: NumberingService | None = None
    ) -> None:
        self._repository = repository
        self._numbering = numbering or NumberingService()

    def execute(self, risk: RiskOpportunity) -> RiskOpportunity:
        if not risk.title.strip():
            raise ValueError("Risk/opportunity title is required")
        risk.title = risk.title.strip()
        if not risk.number.strip():
            risk.number = self._numbering.next_number(
                "risk", [r.number for r in self._repository.list_risks()]
            )
        is_new = self._repository.get_risk(risk.id) is None
        saved = self._repository.save_risk(risk)
        _audit(
            self._repository,
            "risk_opportunity",
            saved.id,
            f"{'Created' if is_new else 'Updated'} {saved.kind.value} {saved.number}",
            AuditActionType.CREATE if is_new else AuditActionType.UPDATE,
        )
        return saved


class DeleteRiskUseCase:
    def __init__(self, repository: RiskRepository) -> None:
        self._repository = repository

    def execute(self, entity_id: str) -> None:
        self._repository.delete_risk(entity_id)


class ExportOverviewPdfUseCase:
    def __init__(
        self,
        repository: QmsRepository,
        pdf_exporter: QmsOverviewPdfExporter,
        monitoring: MonitoringService | None = None,
    ) -> None:
        self._repository = repository
        self._pdf_exporter = pdf_exporter
        self._monitoring = monitoring or MonitoringService()

    def execute(self, path: Path) -> Path:
        snapshot = self._repository.snapshot()
        return self._pdf_exporter.export(
            snapshot,
            path,
            due_items=self._monitoring.evaluate(snapshot),
            audit_events=self._repository.list_audit_events(),
        )
