"""SQLite repository for Person aggregates."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from pycommon.workflow import Approval, ApprovalRole
from pycompetence.domain.models import (
    AuditActionType,
    AuditEvent,
    Authorisation,
    AuthorisationStatus,
    CompetenceEvent,
    DocumentStatus,
    EventKind,
    Person,
    RoleAssignment,
    TargetKind,
)
from pycompetence.infrastructure.models_orm import (
    AuditEventRow,
    AuthorisationApprovalRow,
    AuthorisationRow,
    CompetenceEventRow,
    PersonRow,
    RoleAssignmentRow,
)

_PERSON_LOAD = (
    selectinload(PersonRow.roles),
    selectinload(PersonRow.authorisations).selectinload(AuthorisationRow.events),
    selectinload(PersonRow.authorisations).selectinload(AuthorisationRow.approvals),
)


class SqlitePersonRepository:
    def __init__(self, session_factory: Callable[[], Session]) -> None:
        self._session_factory = session_factory

    def add(self, person: Person) -> Person:
        with self._session_factory() as session:
            session.add(self._to_row(person))
            session.commit()
            return self._load(session, person.id)

    def get(self, person_id: str) -> Person | None:
        with self._session_factory() as session:
            row = session.scalars(
                select(PersonRow)
                .options(*_PERSON_LOAD)
                .where(PersonRow.id == person_id)
            ).first()
            return self._to_domain(row) if row is not None else None

    def list(self) -> list[Person]:
        with self._session_factory() as session:
            rows = session.scalars(
                select(PersonRow).options(*_PERSON_LOAD).order_by(PersonRow.full_name)
            ).all()
            return [self._to_domain(row) for row in rows]

    def update(self, person: Person) -> Person:
        with self._session_factory() as session:
            existing = session.scalars(
                select(PersonRow)
                .options(*_PERSON_LOAD)
                .where(PersonRow.id == person.id)
            ).first()
            if existing is None:
                raise KeyError(f"Person not found: {person.id}")
            person.updated_at = datetime.now(timezone.utc)
            self._apply(existing, person)
            session.commit()
            return self._load(session, person.id)

    def delete(self, person_id: str) -> None:
        with self._session_factory() as session:
            row = session.get(PersonRow, person_id)
            if row is None:
                return
            session.delete(row)
            session.commit()

    def add_audit_event(self, event: AuditEvent) -> AuditEvent:
        with self._session_factory() as session:
            row = AuditEventRow(
                id=event.id,
                person_id=event.person_id,
                timestamp=event.timestamp,
                username=event.username,
                action_type=event.action_type.value,
                detail=event.detail,
            )
            session.add(row)
            session.commit()
            return AuditEvent(
                id=row.id,
                person_id=row.person_id,
                timestamp=row.timestamp,
                username=row.username,
                action_type=AuditActionType(row.action_type),
                detail=row.detail,
            )

    def list_audit_events(self, person_id: str) -> list[AuditEvent]:
        with self._session_factory() as session:
            rows = session.scalars(
                select(AuditEventRow)
                .where(AuditEventRow.person_id == person_id)
                .order_by(AuditEventRow.timestamp.desc())
            ).all()
            return [
                AuditEvent(
                    id=row.id,
                    person_id=row.person_id,
                    timestamp=row.timestamp,
                    username=row.username,
                    action_type=AuditActionType(row.action_type or "UPDATE"),
                    detail=row.detail,
                )
                for row in rows
            ]

    def _load(self, session: Session, person_id: str) -> Person:
        row = session.scalars(
            select(PersonRow)
            .options(*_PERSON_LOAD)
            .where(PersonRow.id == person_id)
        ).first()
        if row is None:
            raise KeyError(f"Person not found: {person_id}")
        return self._to_domain(row)

    def _to_row(self, person: Person) -> PersonRow:
        row = PersonRow(
            id=person.id,
            full_name=person.full_name,
            employee_code=person.employee_code,
            active=person.active,
            department=person.department,
            email=person.email,
            notes=person.notes,
            created_at=person.created_at,
            updated_at=person.updated_at,
        )
        self._sync_children(row, person)
        return row

    def _apply(self, row: PersonRow, person: Person) -> None:
        row.full_name = person.full_name
        row.employee_code = person.employee_code
        row.active = person.active
        row.department = person.department
        row.email = person.email
        row.notes = person.notes
        row.updated_at = person.updated_at
        self._sync_children(row, person)

    def _sync_children(self, row: PersonRow, person: Person) -> None:
        row.roles.clear()
        for role in person.roles:
            row.roles.append(
                RoleAssignmentRow(
                    id=role.id,
                    person_id=person.id,
                    title=role.title,
                    responsibilities=role.responsibilities,
                    start_date=role.start_date,
                    end_date=role.end_date,
                )
            )
        row.authorisations.clear()
        for auth in person.authorisations:
            auth_row = AuthorisationRow(
                id=auth.id,
                person_id=person.id,
                target_kind=auth.target_kind.value,
                target_code=auth.target_code,
                target_label=auth.target_label,
                status=auth.status.value,
                document_status=auth.document_status.value,
                submitted_by=auth.submitted_by,
                change_reason=auth.change_reason,
                requalification_interval_months=auth.requalification_interval_months,
                next_review_due=auth.next_review_due,
                authorised_on=auth.authorised_on,
                authorised_by=auth.authorised_by,
                notes=auth.notes,
                updated_at=auth.updated_at,
            )
            for event in auth.events:
                auth_row.events.append(
                    CompetenceEventRow(
                        id=event.id,
                        authorisation_id=auth.id,
                        kind=event.kind.value,
                        event_date=event.event_date,
                        description=event.description,
                        performed_by=event.performed_by,
                        outcome=event.outcome,
                        attachment_path=event.attachment_path,
                        notes=event.notes,
                    )
                )
            for approval in auth.approvals:
                auth_row.approvals.append(
                    AuthorisationApprovalRow(
                        id=approval.id,
                        authorisation_id=auth.id,
                        role=approval.role.value,
                        username=approval.username,
                        comment=approval.comment,
                        decided_at=approval.decided_at,
                    )
                )
            row.authorisations.append(auth_row)

    def _to_domain(self, row: PersonRow) -> Person:
        return Person(
            id=row.id,
            full_name=row.full_name,
            employee_code=row.employee_code,
            active=row.active,
            department=row.department,
            email=row.email,
            notes=row.notes,
            created_at=row.created_at,
            updated_at=row.updated_at,
            roles=[
                RoleAssignment(
                    id=role.id,
                    title=role.title,
                    responsibilities=role.responsibilities,
                    start_date=role.start_date,
                    end_date=role.end_date,
                )
                for role in row.roles
            ],
            authorisations=[
                Authorisation(
                    id=auth.id,
                    target_kind=TargetKind(auth.target_kind),
                    target_code=auth.target_code,
                    target_label=auth.target_label,
                    status=AuthorisationStatus(auth.status),
                    document_status=DocumentStatus(auth.document_status),
                    submitted_by=getattr(auth, "submitted_by", "") or "",
                    change_reason=getattr(auth, "change_reason", "") or "",
                    requalification_interval_months=auth.requalification_interval_months,
                    next_review_due=auth.next_review_due,
                    authorised_on=auth.authorised_on,
                    authorised_by=auth.authorised_by,
                    notes=auth.notes,
                    updated_at=getattr(auth, "updated_at", None)
                    or datetime.now(timezone.utc),
                    events=[
                        CompetenceEvent(
                            id=event.id,
                            kind=EventKind(event.kind),
                            event_date=event.event_date,
                            description=event.description,
                            performed_by=event.performed_by,
                            outcome=event.outcome,
                            attachment_path=event.attachment_path,
                            notes=event.notes,
                        )
                        for event in auth.events
                    ],
                    approvals=[
                        Approval(
                            id=item.id,
                            role=ApprovalRole(item.role),
                            username=item.username,
                            comment=item.comment,
                            decided_at=item.decided_at,
                        )
                        for item in getattr(auth, "approvals", []) or []
                    ],
                )
                for auth in row.authorisations
            ],
        )
