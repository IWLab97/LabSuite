"""Application use cases — orchestration without UI or ORM details."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from pycommon.identity import current_username
from pycompetence.domain.models import (
    AuditActionType,
    AuditEvent,
    Authorisation,
    DocumentStatus,
    Person,
)
from pycompetence.domain.exporters import PersonPdfExporter
from pycompetence.domain.repositories import PersonRepository
from pycompetence.domain.services import AuthorisationService, DocumentControlService

_SCALAR_FIELDS = (
    "full_name",
    "employee_code",
    "active",
    "department",
    "email",
    "notes",
)


def _field_value(person: Person, name: str) -> str:
    value = getattr(person, name)
    return str(value) if value is not None else ""


def _diff_scalars(before: Person, after: Person) -> list[str]:
    changes: list[str] = []
    for name in _SCALAR_FIELDS:
        old = _field_value(before, name)
        new = _field_value(after, name)
        if old != new:
            changes.append(f"{name}: {old!r} → {new!r}")
    return changes


def _find_authorisation(person: Person, authorisation_id: str) -> Authorisation:
    for auth in person.authorisations:
        if auth.id == authorisation_id:
            return auth
    raise KeyError(f"Authorisation not found: {authorisation_id}")


class ListPersonsUseCase:
    def __init__(self, repository: PersonRepository) -> None:
        self._repository = repository

    def execute(self) -> list[Person]:
        return self._repository.list()


class GetPersonUseCase:
    def __init__(self, repository: PersonRepository) -> None:
        self._repository = repository

    def execute(self, person_id: str) -> Person:
        person = self._repository.get(person_id)
        if person is None:
            raise KeyError(f"Person not found: {person_id}")
        return person


class CreatePersonUseCase:
    def __init__(self, repository: PersonRepository) -> None:
        self._repository = repository

    def execute(self, full_name: str, employee_code: str = "") -> Person:
        cleaned = full_name.strip()
        if not cleaned:
            raise ValueError("Person name must not be empty")
        person = Person(
            full_name=cleaned,
            employee_code=employee_code.strip(),
            updated_at=datetime.now(timezone.utc),
        )
        created = self._repository.add(person)
        self._repository.add_audit_event(
            AuditEvent(
                person_id=created.id,
                username=current_username(),
                action_type=AuditActionType.CREATE,
                detail=f"Created person “{created.full_name}”",
            )
        )
        return created


class SavePersonUseCase:
    def __init__(
        self,
        repository: PersonRepository,
        authorisation_service: AuthorisationService | None = None,
    ) -> None:
        self._repository = repository
        self._authorisation = authorisation_service or AuthorisationService()

    def execute(self, person: Person) -> Person:
        cleaned = person.full_name.strip()
        if not cleaned:
            raise ValueError("Person name must not be empty")
        person.full_name = cleaned
        for auth in person.authorisations:
            auth.target_code = auth.target_code.strip()
            if not auth.target_code:
                raise ValueError("Authorisation target code must not be empty")

        previous = self._repository.get(person.id)
        status_details = self._authorisation.apply_to_person(person)
        saved = self._repository.update(person)

        user = current_username()
        if previous is not None:
            changes = _diff_scalars(previous, saved)
            if changes:
                self._repository.add_audit_event(
                    AuditEvent(
                        person_id=saved.id,
                        username=user,
                        action_type=AuditActionType.UPDATE,
                        detail="; ".join(changes),
                    )
                )
            else:
                self._repository.add_audit_event(
                    AuditEvent(
                        person_id=saved.id,
                        username=user,
                        action_type=AuditActionType.UPDATE,
                        detail="Saved roles / authorisations / events",
                    )
                )
        for detail in status_details:
            self._repository.add_audit_event(
                AuditEvent(
                    person_id=saved.id,
                    username=user,
                    action_type=AuditActionType.STATUS,
                    detail=detail,
                )
            )
        return saved


class DeletePersonUseCase:
    def __init__(self, repository: PersonRepository) -> None:
        self._repository = repository

    def execute(self, person_id: str) -> None:
        self._repository.delete(person_id)


class ListAuditEventsUseCase:
    def __init__(self, repository: PersonRepository) -> None:
        self._repository = repository

    def execute(self, person_id: str) -> list[AuditEvent]:
        return self._repository.list_audit_events(person_id)


class ExportPersonDossierUseCase:
    def __init__(
        self,
        repository: PersonRepository,
        pdf_exporter: PersonPdfExporter,
    ) -> None:
        self._repository = repository
        self._pdf_exporter = pdf_exporter

    def execute(self, person_id: str, path: Path) -> Path:
        person = self._repository.get(person_id)
        if person is None:
            raise KeyError(f"Person not found: {person_id}")
        events = self._repository.list_audit_events(person_id)
        return self._pdf_exporter.export(person, path, audit_events=events)


class SubmitAuthorisationUseCase:
    def __init__(
        self,
        repository: PersonRepository,
        document_control: DocumentControlService | None = None,
    ) -> None:
        self._repository = repository
        self._documents = document_control or DocumentControlService()

    def execute(
        self,
        person_id: str,
        authorisation_id: str,
        *,
        username: str = "",
        reason: str = "Submitted for review",
    ) -> Person:
        person = self._repository.get(person_id)
        if person is None:
            raise KeyError(f"Person not found: {person_id}")
        auth = _find_authorisation(person, authorisation_id)
        user = username.strip() or current_username()
        self._documents.submit_for_review(auth, username=user, reason=reason)
        saved = self._repository.update(person)
        self._repository.add_audit_event(
            AuditEvent(
                person_id=saved.id,
                username=user,
                action_type=AuditActionType.APPROVAL,
                detail=f"Submitted {auth.target_code} for review",
            )
        )
        return saved


class ApproveAuthorisationUseCase:
    def __init__(
        self,
        repository: PersonRepository,
        document_control: DocumentControlService | None = None,
        authorisation_service: AuthorisationService | None = None,
    ) -> None:
        self._repository = repository
        self._documents = document_control or DocumentControlService()
        self._authorisation = authorisation_service or AuthorisationService()

    def execute(
        self, person_id: str, authorisation_id: str, *, approved_by: str = ""
    ) -> Person:
        person = self._repository.get(person_id)
        if person is None:
            raise KeyError(f"Person not found: {person_id}")
        auth = _find_authorisation(person, authorisation_id)
        user = approved_by.strip() or current_username()
        self._documents.approve(auth, username=user)
        details = self._authorisation.evaluate(auth)
        saved = self._repository.update(person)
        self._repository.add_audit_event(
            AuditEvent(
                person_id=saved.id,
                username=user,
                action_type=AuditActionType.APPROVAL,
                detail=f"Approved {auth.target_code} ({DocumentStatus.APPROVED.value})",
            )
        )
        for detail in details:
            self._repository.add_audit_event(
                AuditEvent(
                    person_id=saved.id,
                    username=user,
                    action_type=AuditActionType.STATUS,
                    detail=detail,
                )
            )
        return saved


class RejectAuthorisationUseCase:
    def __init__(
        self,
        repository: PersonRepository,
        document_control: DocumentControlService | None = None,
    ) -> None:
        self._repository = repository
        self._documents = document_control or DocumentControlService()

    def execute(
        self, person_id: str, authorisation_id: str, *, username: str = ""
    ) -> Person:
        person = self._repository.get(person_id)
        if person is None:
            raise KeyError(f"Person not found: {person_id}")
        auth = _find_authorisation(person, authorisation_id)
        user = username.strip() or current_username()
        self._documents.reject_to_draft(auth, username=user)
        saved = self._repository.update(person)
        self._repository.add_audit_event(
            AuditEvent(
                person_id=saved.id,
                username=user,
                action_type=AuditActionType.APPROVAL,
                detail=f"Rejected review for {auth.target_code}",
            )
        )
        return saved


class ObsoleteAuthorisationUseCase:
    def __init__(
        self,
        repository: PersonRepository,
        document_control: DocumentControlService | None = None,
    ) -> None:
        self._repository = repository
        self._documents = document_control or DocumentControlService()

    def execute(
        self,
        person_id: str,
        authorisation_id: str,
        *,
        username: str = "",
        reason: str = "",
    ) -> Person:
        person = self._repository.get(person_id)
        if person is None:
            raise KeyError(f"Person not found: {person_id}")
        auth = _find_authorisation(person, authorisation_id)
        user = username.strip() or current_username()
        self._documents.obsolete(auth, username=user, reason=reason)
        saved = self._repository.update(person)
        self._repository.add_audit_event(
            AuditEvent(
                person_id=saved.id,
                username=user,
                action_type=AuditActionType.APPROVAL,
                detail=f"Obsoleted {auth.target_code}",
            )
        )
        return saved
