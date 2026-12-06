"""SQLite repository for all PyQMS entities."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from pyqms.domain.models import (
    ActionStatus,
    AuditActionType,
    AuditEvent,
    AuditFinding,
    AuditKind,
    AuditRecord,
    AuditStatus,
    Capa,
    CapaAction,
    CapaKind,
    CapaStatus,
    ChangeRequest,
    ChangeStatus,
    Complaint,
    ComplaintStatus,
    ControlledDocument,
    DocumentStatus,
    DocumentType,
    EventKind,
    EventStatus,
    FindingClassification,
    IndicatorFrequency,
    IndicatorReading,
    ManagementReview,
    QualityEvent,
    QualityIndicator,
    QmsSnapshot,
    ReviewStatus,
    RiskKind,
    RiskOpportunity,
    RiskStatus,
    Severity,
)
from pyqms.infrastructure.models_orm import (
    AuditEventRow,
    AuditFindingRow,
    AuditRecordRow,
    CapaActionRow,
    CapaRow,
    ChangeRequestRow,
    ComplaintRow,
    ControlledDocumentRow,
    IndicatorReadingRow,
    ManagementReviewRow,
    QualityEventRow,
    QualityIndicatorRow,
    RiskOpportunityRow,
)


def _now() -> datetime:
    return datetime.now(timezone.utc)


class SqliteQmsRepository:
    def __init__(self, session_factory: Callable[[], Session]) -> None:
        self._session_factory = session_factory

    def snapshot(self) -> QmsSnapshot:
        return QmsSnapshot(
            documents=self.list_documents(),
            events=self.list_events(),
            capas=self.list_capas(),
            changes=self.list_changes(),
            complaints=self.list_complaints(),
            audits=self.list_audits(),
            reviews=self.list_reviews(),
            indicators=self.list_indicators(),
            risks=self.list_risks(),
        )

    # --- documents ---
    def list_documents(self) -> list[ControlledDocument]:
        with self._session_factory() as session:
            rows = session.scalars(
                select(ControlledDocumentRow).order_by(ControlledDocumentRow.number)
            ).all()
            return [self._doc_to_domain(r) for r in rows]

    def get_document(self, entity_id: str) -> ControlledDocument | None:
        with self._session_factory() as session:
            row = session.get(ControlledDocumentRow, entity_id)
            return self._doc_to_domain(row) if row else None

    def save_document(self, document: ControlledDocument) -> ControlledDocument:
        with self._session_factory() as session:
            document.updated_at = _now()
            row = session.get(ControlledDocumentRow, document.id)
            if row is None:
                row = ControlledDocumentRow(id=document.id, created_at=document.created_at)
                session.add(row)
            self._apply_doc(row, document)
            session.commit()
            return self._doc_to_domain(row)

    def delete_document(self, entity_id: str) -> None:
        self._delete(ControlledDocumentRow, entity_id)

    # --- events ---
    def list_events(self) -> list[QualityEvent]:
        with self._session_factory() as session:
            rows = session.scalars(
                select(QualityEventRow).order_by(QualityEventRow.number)
            ).all()
            return [self._event_to_domain(r) for r in rows]

    def get_event(self, entity_id: str) -> QualityEvent | None:
        with self._session_factory() as session:
            row = session.get(QualityEventRow, entity_id)
            return self._event_to_domain(row) if row else None

    def save_event(self, event: QualityEvent) -> QualityEvent:
        with self._session_factory() as session:
            event.updated_at = _now()
            row = session.get(QualityEventRow, event.id)
            if row is None:
                row = QualityEventRow(id=event.id, created_at=event.created_at)
                session.add(row)
            self._apply_event(row, event)
            session.commit()
            return self._event_to_domain(row)

    def delete_event(self, entity_id: str) -> None:
        self._delete(QualityEventRow, entity_id)

    # --- capas ---
    def list_capas(self) -> list[Capa]:
        with self._session_factory() as session:
            rows = session.scalars(
                select(CapaRow)
                .options(selectinload(CapaRow.actions))
                .order_by(CapaRow.number)
            ).all()
            return [self._capa_to_domain(r) for r in rows]

    def get_capa(self, entity_id: str) -> Capa | None:
        with self._session_factory() as session:
            row = session.scalars(
                select(CapaRow)
                .options(selectinload(CapaRow.actions))
                .where(CapaRow.id == entity_id)
            ).first()
            return self._capa_to_domain(row) if row else None

    def save_capa(self, capa: Capa) -> Capa:
        with self._session_factory() as session:
            capa.updated_at = _now()
            row = session.scalars(
                select(CapaRow)
                .options(selectinload(CapaRow.actions))
                .where(CapaRow.id == capa.id)
            ).first()
            if row is None:
                row = CapaRow(id=capa.id, created_at=capa.created_at)
                session.add(row)
            self._apply_capa(row, capa)
            session.commit()
            return self.get_capa(capa.id)  # type: ignore[return-value]

    def delete_capa(self, entity_id: str) -> None:
        self._delete(CapaRow, entity_id)

    # --- changes ---
    def list_changes(self) -> list[ChangeRequest]:
        with self._session_factory() as session:
            rows = session.scalars(
                select(ChangeRequestRow).order_by(ChangeRequestRow.number)
            ).all()
            return [self._change_to_domain(r) for r in rows]

    def get_change(self, entity_id: str) -> ChangeRequest | None:
        with self._session_factory() as session:
            row = session.get(ChangeRequestRow, entity_id)
            return self._change_to_domain(row) if row else None

    def save_change(self, change: ChangeRequest) -> ChangeRequest:
        with self._session_factory() as session:
            change.updated_at = _now()
            row = session.get(ChangeRequestRow, change.id)
            if row is None:
                row = ChangeRequestRow(id=change.id, created_at=change.created_at)
                session.add(row)
            self._apply_change(row, change)
            session.commit()
            return self._change_to_domain(row)

    def delete_change(self, entity_id: str) -> None:
        self._delete(ChangeRequestRow, entity_id)

    # --- complaints ---
    def list_complaints(self) -> list[Complaint]:
        with self._session_factory() as session:
            rows = session.scalars(
                select(ComplaintRow).order_by(ComplaintRow.number)
            ).all()
            return [self._complaint_to_domain(r) for r in rows]

    def get_complaint(self, entity_id: str) -> Complaint | None:
        with self._session_factory() as session:
            row = session.get(ComplaintRow, entity_id)
            return self._complaint_to_domain(row) if row else None

    def save_complaint(self, complaint: Complaint) -> Complaint:
        with self._session_factory() as session:
            complaint.updated_at = _now()
            row = session.get(ComplaintRow, complaint.id)
            if row is None:
                row = ComplaintRow(id=complaint.id, created_at=complaint.created_at)
                session.add(row)
            self._apply_complaint(row, complaint)
            session.commit()
            return self._complaint_to_domain(row)

    def delete_complaint(self, entity_id: str) -> None:
        self._delete(ComplaintRow, entity_id)

    # --- audits ---
    def list_audits(self) -> list[AuditRecord]:
        with self._session_factory() as session:
            rows = session.scalars(
                select(AuditRecordRow)
                .options(selectinload(AuditRecordRow.findings))
                .order_by(AuditRecordRow.number)
            ).all()
            return [self._audit_to_domain(r) for r in rows]

    def get_audit(self, entity_id: str) -> AuditRecord | None:
        with self._session_factory() as session:
            row = session.scalars(
                select(AuditRecordRow)
                .options(selectinload(AuditRecordRow.findings))
                .where(AuditRecordRow.id == entity_id)
            ).first()
            return self._audit_to_domain(row) if row else None

    def save_audit(self, audit: AuditRecord) -> AuditRecord:
        with self._session_factory() as session:
            audit.updated_at = _now()
            row = session.scalars(
                select(AuditRecordRow)
                .options(selectinload(AuditRecordRow.findings))
                .where(AuditRecordRow.id == audit.id)
            ).first()
            if row is None:
                row = AuditRecordRow(id=audit.id, created_at=audit.created_at)
                session.add(row)
            self._apply_audit(row, audit)
            session.commit()
            return self.get_audit(audit.id)  # type: ignore[return-value]

    def delete_audit(self, entity_id: str) -> None:
        self._delete(AuditRecordRow, entity_id)

    # --- reviews ---
    def list_reviews(self) -> list[ManagementReview]:
        with self._session_factory() as session:
            rows = session.scalars(
                select(ManagementReviewRow).order_by(ManagementReviewRow.number)
            ).all()
            return [self._review_to_domain(r) for r in rows]

    def get_review(self, entity_id: str) -> ManagementReview | None:
        with self._session_factory() as session:
            row = session.get(ManagementReviewRow, entity_id)
            return self._review_to_domain(row) if row else None

    def save_review(self, review: ManagementReview) -> ManagementReview:
        with self._session_factory() as session:
            review.updated_at = _now()
            row = session.get(ManagementReviewRow, review.id)
            if row is None:
                row = ManagementReviewRow(id=review.id, created_at=review.created_at)
                session.add(row)
            self._apply_review(row, review)
            session.commit()
            return self._review_to_domain(row)

    def delete_review(self, entity_id: str) -> None:
        self._delete(ManagementReviewRow, entity_id)

    # --- indicators ---
    def list_indicators(self) -> list[QualityIndicator]:
        with self._session_factory() as session:
            rows = session.scalars(
                select(QualityIndicatorRow)
                .options(selectinload(QualityIndicatorRow.readings))
                .order_by(QualityIndicatorRow.number)
            ).all()
            return [self._indicator_to_domain(r) for r in rows]

    def get_indicator(self, entity_id: str) -> QualityIndicator | None:
        with self._session_factory() as session:
            row = session.scalars(
                select(QualityIndicatorRow)
                .options(selectinload(QualityIndicatorRow.readings))
                .where(QualityIndicatorRow.id == entity_id)
            ).first()
            return self._indicator_to_domain(row) if row else None

    def save_indicator(self, indicator: QualityIndicator) -> QualityIndicator:
        with self._session_factory() as session:
            indicator.updated_at = _now()
            row = session.scalars(
                select(QualityIndicatorRow)
                .options(selectinload(QualityIndicatorRow.readings))
                .where(QualityIndicatorRow.id == indicator.id)
            ).first()
            if row is None:
                row = QualityIndicatorRow(id=indicator.id, created_at=indicator.created_at)
                session.add(row)
            self._apply_indicator(row, indicator)
            session.commit()
            return self.get_indicator(indicator.id)  # type: ignore[return-value]

    def delete_indicator(self, entity_id: str) -> None:
        self._delete(QualityIndicatorRow, entity_id)

    # --- risks ---
    def list_risks(self) -> list[RiskOpportunity]:
        with self._session_factory() as session:
            rows = session.scalars(
                select(RiskOpportunityRow).order_by(RiskOpportunityRow.number)
            ).all()
            return [self._risk_to_domain(r) for r in rows]

    def get_risk(self, entity_id: str) -> RiskOpportunity | None:
        with self._session_factory() as session:
            row = session.get(RiskOpportunityRow, entity_id)
            return self._risk_to_domain(row) if row else None

    def save_risk(self, risk: RiskOpportunity) -> RiskOpportunity:
        with self._session_factory() as session:
            risk.updated_at = _now()
            row = session.get(RiskOpportunityRow, risk.id)
            if row is None:
                row = RiskOpportunityRow(id=risk.id, created_at=risk.created_at)
                session.add(row)
            self._apply_risk(row, risk)
            session.commit()
            return self._risk_to_domain(row)

    def delete_risk(self, entity_id: str) -> None:
        self._delete(RiskOpportunityRow, entity_id)

    # --- audit trail ---
    def add_audit_event(self, event: AuditEvent) -> AuditEvent:
        with self._session_factory() as session:
            row = AuditEventRow(
                id=event.id,
                entity_type=event.entity_type,
                entity_id=event.entity_id,
                timestamp=event.timestamp,
                username=event.username,
                action_type=event.action_type.value,
                detail=event.detail,
            )
            session.add(row)
            session.commit()
            return event

    def list_audit_events(
        self, *, entity_type: str | None = None, entity_id: str | None = None
    ) -> list[AuditEvent]:
        with self._session_factory() as session:
            stmt = select(AuditEventRow).order_by(AuditEventRow.timestamp.desc())
            if entity_type:
                stmt = stmt.where(AuditEventRow.entity_type == entity_type)
            if entity_id:
                stmt = stmt.where(AuditEventRow.entity_id == entity_id)
            rows = session.scalars(stmt).all()
            return [
                AuditEvent(
                    id=r.id,
                    entity_type=r.entity_type,
                    entity_id=r.entity_id,
                    timestamp=r.timestamp,
                    username=r.username,
                    action_type=AuditActionType(r.action_type or "UPDATE"),
                    detail=r.detail,
                )
                for r in rows
            ]

    def _delete(self, model, entity_id: str) -> None:
        with self._session_factory() as session:
            row = session.get(model, entity_id)
            if row is not None:
                session.delete(row)
                session.commit()

    # --- mappers ---
    def _apply_doc(self, row: ControlledDocumentRow, d: ControlledDocument) -> None:
        row.title = d.title
        row.number = d.number
        row.doc_type = d.doc_type.value
        row.rev_major = d.rev_major
        row.rev_minor = d.rev_minor
        row.document_status = d.document_status.value
        row.owner = d.owner
        row.effective_date = d.effective_date
        row.review_due = d.review_due
        row.attachment_path = d.attachment_path
        row.related_refs = d.related_refs
        row.change_reason = d.change_reason
        row.notes = d.notes
        row.created_at = d.created_at
        row.updated_at = d.updated_at

    def _doc_to_domain(self, row: ControlledDocumentRow) -> ControlledDocument:
        return ControlledDocument(
            id=row.id,
            title=row.title,
            number=row.number,
            doc_type=DocumentType(row.doc_type),
            rev_major=row.rev_major,
            rev_minor=row.rev_minor,
            document_status=DocumentStatus(row.document_status),
            owner=row.owner,
            effective_date=row.effective_date,
            review_due=row.review_due,
            attachment_path=row.attachment_path,
            related_refs=row.related_refs,
            change_reason=row.change_reason,
            notes=row.notes,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )

    def _apply_event(self, row: QualityEventRow, e: QualityEvent) -> None:
        row.title = e.title
        row.kind = e.kind.value
        row.number = e.number
        row.description = e.description
        row.source = e.source
        row.severity = e.severity.value
        row.status = e.status.value
        row.opened_on = e.opened_on
        row.closed_on = e.closed_on
        row.related_refs = e.related_refs
        row.capa_id = e.capa_id
        row.requires_capa = e.requires_capa
        row.notes = e.notes
        row.created_at = e.created_at
        row.updated_at = e.updated_at

    def _event_to_domain(self, row: QualityEventRow) -> QualityEvent:
        return QualityEvent(
            id=row.id,
            title=row.title,
            kind=EventKind(row.kind),
            number=row.number,
            description=row.description,
            source=row.source,
            severity=Severity(row.severity),
            status=EventStatus(row.status),
            opened_on=row.opened_on,
            closed_on=row.closed_on,
            related_refs=row.related_refs,
            capa_id=row.capa_id,
            requires_capa=row.requires_capa,
            notes=row.notes,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )

    def _apply_capa(self, row: CapaRow, c: Capa) -> None:
        row.title = c.title
        row.kind = c.kind.value
        row.number = c.number
        row.linked_event_id = c.linked_event_id
        row.root_cause = c.root_cause
        row.status = c.status.value
        row.due_date = c.due_date
        row.effectiveness_check_due = c.effectiveness_check_due
        row.effectiveness_result = c.effectiveness_result
        row.related_refs = c.related_refs
        row.notes = c.notes
        row.created_at = c.created_at
        row.updated_at = c.updated_at
        row.actions.clear()
        for action in c.actions:
            row.actions.append(
                CapaActionRow(
                    id=action.id,
                    capa_id=c.id,
                    description=action.description,
                    owner=action.owner,
                    due_date=action.due_date,
                    status=action.status.value,
                    completed_on=action.completed_on,
                    notes=action.notes,
                )
            )

    def _capa_to_domain(self, row: CapaRow) -> Capa:
        return Capa(
            id=row.id,
            title=row.title,
            kind=CapaKind(row.kind),
            number=row.number,
            linked_event_id=row.linked_event_id,
            root_cause=row.root_cause,
            status=CapaStatus(row.status),
            due_date=row.due_date,
            effectiveness_check_due=row.effectiveness_check_due,
            effectiveness_result=row.effectiveness_result,
            related_refs=row.related_refs,
            notes=row.notes,
            created_at=row.created_at,
            updated_at=row.updated_at,
            actions=[
                CapaAction(
                    id=a.id,
                    description=a.description,
                    owner=a.owner,
                    due_date=a.due_date,
                    status=ActionStatus(a.status),
                    completed_on=a.completed_on,
                    notes=a.notes,
                )
                for a in row.actions
            ],
        )

    def _apply_change(self, row: ChangeRequestRow, c: ChangeRequest) -> None:
        row.title = c.title
        row.number = c.number
        row.description = c.description
        row.status = c.status.value
        row.proposed_by = c.proposed_by
        row.proposed_on = c.proposed_on
        row.impact_method = c.impact_method
        row.impact_equipment = c.impact_equipment
        row.impact_document = c.impact_document
        row.impact_personnel = c.impact_personnel
        row.impact_standard = c.impact_standard
        row.impact_notes = c.impact_notes
        row.due_date = c.due_date
        row.related_refs = c.related_refs
        row.notes = c.notes
        row.created_at = c.created_at
        row.updated_at = c.updated_at

    def _change_to_domain(self, row: ChangeRequestRow) -> ChangeRequest:
        return ChangeRequest(
            id=row.id,
            title=row.title,
            number=row.number,
            description=row.description,
            status=ChangeStatus(row.status),
            proposed_by=row.proposed_by,
            proposed_on=row.proposed_on,
            impact_method=row.impact_method,
            impact_equipment=row.impact_equipment,
            impact_document=row.impact_document,
            impact_personnel=row.impact_personnel,
            impact_standard=row.impact_standard,
            impact_notes=row.impact_notes,
            due_date=row.due_date,
            related_refs=row.related_refs,
            notes=row.notes,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )

    def _apply_complaint(self, row: ComplaintRow, c: Complaint) -> None:
        row.title = c.title
        row.number = c.number
        row.customer = c.customer
        row.description = c.description
        row.status = c.status.value
        row.received_on = c.received_on
        row.linked_event_id = c.linked_event_id
        row.due_date = c.due_date
        row.notes = c.notes
        row.created_at = c.created_at
        row.updated_at = c.updated_at

    def _complaint_to_domain(self, row: ComplaintRow) -> Complaint:
        return Complaint(
            id=row.id,
            title=row.title,
            number=row.number,
            customer=row.customer,
            description=row.description,
            status=ComplaintStatus(row.status),
            received_on=row.received_on,
            linked_event_id=row.linked_event_id,
            due_date=row.due_date,
            notes=row.notes,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )

    def _apply_audit(self, row: AuditRecordRow, a: AuditRecord) -> None:
        row.title = a.title
        row.kind = a.kind.value
        row.number = a.number
        row.status = a.status.value
        row.scope = a.scope
        row.auditors = a.auditors
        row.planned_on = a.planned_on
        row.performed_on = a.performed_on
        row.related_refs = a.related_refs
        row.notes = a.notes
        row.created_at = a.created_at
        row.updated_at = a.updated_at
        row.findings.clear()
        for finding in a.findings:
            row.findings.append(
                AuditFindingRow(
                    id=finding.id,
                    audit_id=a.id,
                    classification=finding.classification.value,
                    text=finding.text,
                    clause_ref=finding.clause_ref,
                    linked_event_id=finding.linked_event_id,
                )
            )

    def _audit_to_domain(self, row: AuditRecordRow) -> AuditRecord:
        return AuditRecord(
            id=row.id,
            title=row.title,
            kind=AuditKind(row.kind),
            number=row.number,
            status=AuditStatus(row.status),
            scope=row.scope,
            auditors=row.auditors,
            planned_on=row.planned_on,
            performed_on=row.performed_on,
            related_refs=row.related_refs,
            notes=row.notes,
            created_at=row.created_at,
            updated_at=row.updated_at,
            findings=[
                AuditFinding(
                    id=f.id,
                    classification=FindingClassification(f.classification),
                    text=f.text,
                    clause_ref=f.clause_ref,
                    linked_event_id=f.linked_event_id,
                )
                for f in row.findings
            ],
        )

    def _apply_review(self, row: ManagementReviewRow, r: ManagementReview) -> None:
        row.title = r.title
        row.number = r.number
        row.period = r.period
        row.status = r.status.value
        row.held_on = r.held_on
        row.inputs_notes = r.inputs_notes
        row.outputs_notes = r.outputs_notes
        row.actions_due = r.actions_due
        row.notes = r.notes
        row.created_at = r.created_at
        row.updated_at = r.updated_at

    def _review_to_domain(self, row: ManagementReviewRow) -> ManagementReview:
        return ManagementReview(
            id=row.id,
            title=row.title,
            number=row.number,
            period=row.period,
            status=ReviewStatus(row.status),
            held_on=row.held_on,
            inputs_notes=row.inputs_notes,
            outputs_notes=row.outputs_notes,
            actions_due=row.actions_due,
            notes=row.notes,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )

    def _apply_indicator(self, row: QualityIndicatorRow, i: QualityIndicator) -> None:
        row.name = i.name
        row.number = i.number
        row.unit = i.unit
        row.target = i.target
        row.frequency = i.frequency.value
        row.next_due = i.next_due
        row.notes = i.notes
        row.created_at = i.created_at
        row.updated_at = i.updated_at
        row.readings.clear()
        for reading in i.readings:
            row.readings.append(
                IndicatorReadingRow(
                    id=reading.id,
                    indicator_id=i.id,
                    reading_date=reading.reading_date,
                    value=reading.value,
                    notes=reading.notes,
                )
            )

    def _indicator_to_domain(self, row: QualityIndicatorRow) -> QualityIndicator:
        return QualityIndicator(
            id=row.id,
            name=row.name,
            number=row.number,
            unit=row.unit,
            target=row.target,
            frequency=IndicatorFrequency(row.frequency),
            next_due=row.next_due,
            notes=row.notes,
            created_at=row.created_at,
            updated_at=row.updated_at,
            readings=[
                IndicatorReading(
                    id=r.id,
                    reading_date=r.reading_date,
                    value=r.value,
                    notes=r.notes,
                )
                for r in row.readings
            ],
        )

    def _apply_risk(self, row: RiskOpportunityRow, risk: RiskOpportunity) -> None:
        row.title = risk.title
        row.kind = risk.kind.value
        row.number = risk.number
        row.description = risk.description
        row.status = risk.status.value
        row.related_refs = risk.related_refs
        row.actions = risk.actions
        row.review_due = risk.review_due
        row.notes = risk.notes
        row.created_at = risk.created_at
        row.updated_at = risk.updated_at

    def _risk_to_domain(self, row: RiskOpportunityRow) -> RiskOpportunity:
        return RiskOpportunity(
            id=row.id,
            title=row.title,
            kind=RiskKind(row.kind),
            number=row.number,
            description=row.description,
            status=RiskStatus(row.status),
            related_refs=row.related_refs,
            actions=row.actions,
            review_due=row.review_due,
            notes=row.notes,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )
