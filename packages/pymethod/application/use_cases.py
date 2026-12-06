"""Application use cases — orchestration without UI or ORM details."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from pycommon.identity import current_username
from pymethod.domain.models import (
    AuditEvent,
    ChangeKind,
    Method,
    MethodStatus,
    MethodType,
    default_accreditation_checks,
    default_method_code,
    default_validation_mode,
)
from pymethod.domain.exporters import MethodPdfExporter
from pymethod.domain.repositories import MethodRepository
from pymethod.domain.services import DocumentControlService, MonitoringService


def _username() -> str:
    return current_username()


class ListMethodsUseCase:
    def __init__(self, repository: MethodRepository) -> None:
        self._repository = repository

    def execute(self) -> list[Method]:
        return self._repository.list()


class GetMethodUseCase:
    def __init__(self, repository: MethodRepository) -> None:
        self._repository = repository

    def execute(self, method_id: str) -> Method:
        method = self._repository.get(method_id)
        if method is None:
            raise KeyError(f"Method not found: {method_id}")
        return method


class CreateMethodUseCase:
    def __init__(self, repository: MethodRepository) -> None:
        self._repository = repository

    def execute(
        self,
        name: str,
        method_type: MethodType | str = MethodType.STANDARD,
        *,
        code: str = "",
    ) -> Method:
        cleaned_name = name.strip()
        if not cleaned_name:
            raise ValueError("Method name must not be empty")

        resolved_type = (
            method_type
            if isinstance(method_type, MethodType)
            else MethodType(method_type)
        )
        method = Method(
            name=cleaned_name,
            method_type=resolved_type,
            status=MethodStatus.DRAFT,
            validation_mode=default_validation_mode(resolved_type),
            accreditation_checks=default_accreditation_checks(),
            updated_at=datetime.now(timezone.utc),
        )
        if code.strip():
            method.code = code.strip()
        elif not method.code:
            method.code = default_method_code(method.id)
        created = self._repository.add(method)
        self._repository.add_audit_event(
            AuditEvent(
                method_id=created.id,
                username=_username(),
                detail=(
                    f"Created method “{created.name}” "
                    f"({created.code} Rev {created.revision_label})"
                ),
            )
        )
        return created


class SaveMethodUseCase:
    def __init__(
        self,
        repository: MethodRepository,
        monitoring: MonitoringService | None = None,
        document_control: DocumentControlService | None = None,
    ) -> None:
        self._repository = repository
        self._monitoring = monitoring or MonitoringService()
        self._document_control = document_control or DocumentControlService()

    def execute(self, method: Method) -> Method:
        self._document_control.ensure_editable(method)
        cleaned_name = method.name.strip()
        if not cleaned_name:
            raise ValueError("Method name must not be empty")
        method.name = cleaned_name
        if method.code.strip():
            method.code = method.code.strip()
        else:
            method.code = default_method_code(method.id)
        method.enforce_operator_gates()
        if method.validation_mode is None:
            method.validation_mode = default_validation_mode(method.method_type)
        if not method.accreditation_checks:
            method.accreditation_checks = default_accreditation_checks()

        guard_detail = self._monitoring.apply_status_guard(method)
        saved = self._repository.update(method)
        self._repository.add_audit_event(
            AuditEvent(
                method_id=saved.id,
                username=_username(),
                detail=f"Saved method “{saved.name}”",
            )
        )
        if guard_detail:
            self._repository.add_audit_event(
                AuditEvent(
                    method_id=saved.id,
                    username=_username(),
                    detail=guard_detail,
                )
            )
        return saved


class SubmitForReviewUseCase:
    def __init__(
        self,
        repository: MethodRepository,
        document_control: DocumentControlService | None = None,
    ) -> None:
        self._repository = repository
        self._document_control = document_control or DocumentControlService()

    def execute(self, method_id: str, reason: str, *, username: str | None = None) -> Method:
        method = self._require(method_id)
        user = username or _username()
        self._document_control.submit_for_review(method, username=user, reason=reason)
        saved = self._repository.update(method)
        self._repository.add_audit_event(
            AuditEvent(
                method_id=saved.id,
                username=user,
                detail=(
                    f"DOCUMENT: SUBMITTED Rev {saved.revision_label} "
                    f"({saved.change_kind.value}) — {saved.change_reason}"
                ),
            )
        )
        return saved

    def _require(self, method_id: str) -> Method:
        method = self._repository.get(method_id)
        if method is None:
            raise KeyError(f"Method not found: {method_id}")
        return method


class RejectReviewUseCase:
    def __init__(
        self,
        repository: MethodRepository,
        document_control: DocumentControlService | None = None,
    ) -> None:
        self._repository = repository
        self._document_control = document_control or DocumentControlService()

    def execute(
        self,
        method_id: str,
        comment: str = "",
        *,
        username: str | None = None,
    ) -> Method:
        method = self._require(method_id)
        user = username or _username()
        self._document_control.reject_to_draft(method, username=user, comment=comment)
        saved = self._repository.update(method)
        self._repository.add_audit_event(
            AuditEvent(
                method_id=saved.id,
                username=user,
                detail=f"DOCUMENT: REJECTED to DRAFT Rev {saved.revision_label}",
            )
        )
        return saved

    def _require(self, method_id: str) -> Method:
        method = self._repository.get(method_id)
        if method is None:
            raise KeyError(f"Method not found: {method_id}")
        return method


class ApproveMethodUseCase:
    def __init__(
        self,
        repository: MethodRepository,
        document_control: DocumentControlService | None = None,
    ) -> None:
        self._repository = repository
        self._document_control = document_control or DocumentControlService()

    def execute(
        self,
        method_id: str,
        comment: str = "",
        *,
        username: str | None = None,
    ) -> Method:
        method = self._require(method_id)
        user = username or _username()
        self._document_control.approve(method, username=user, comment=comment)
        saved = self._repository.update(method)
        self._repository.add_audit_event(
            AuditEvent(
                method_id=saved.id,
                username=user,
                detail=f"DOCUMENT: APPROVED Rev {saved.revision_label} by {user}",
            )
        )
        return saved

    def _require(self, method_id: str) -> Method:
        method = self._repository.get(method_id)
        if method is None:
            raise KeyError(f"Method not found: {method_id}")
        return method


class CreateMethodRevisionUseCase:
    def __init__(
        self,
        repository: MethodRepository,
        document_control: DocumentControlService | None = None,
    ) -> None:
        self._repository = repository
        self._document_control = document_control or DocumentControlService()

    def execute(
        self,
        method_id: str,
        change_kind: ChangeKind | str,
        reason: str,
        *,
        username: str | None = None,
    ) -> Method:
        source = self._repository.get(method_id)
        if source is None:
            raise KeyError(f"Method not found: {method_id}")
        resolved_kind = (
            change_kind
            if isinstance(change_kind, ChangeKind)
            else ChangeKind(change_kind)
        )
        user = username or _username()
        clone = self._document_control.create_revision(
            source,
            change_kind=resolved_kind,
            reason=reason,
            username=user,
        )
        self._repository.update(source)
        self._repository.add_audit_event(
            AuditEvent(
                method_id=source.id,
                username=user,
                detail=(
                    f"DOCUMENT: SUPERSEDED Rev {source.revision_label} "
                    f"→ new Rev {clone.revision_label}"
                ),
            )
        )
        created = self._repository.add(clone)
        self._repository.add_audit_event(
            AuditEvent(
                method_id=created.id,
                username=user,
                detail=(
                    f"DOCUMENT: NEW REVISION {created.code} Rev {created.revision_label} "
                    f"({created.change_kind.value}) — {created.change_reason}"
                ),
            )
        )
        return created


class ObsoleteMethodUseCase:
    def __init__(
        self,
        repository: MethodRepository,
        document_control: DocumentControlService | None = None,
    ) -> None:
        self._repository = repository
        self._document_control = document_control or DocumentControlService()

    def execute(
        self,
        method_id: str,
        reason: str = "",
        *,
        username: str | None = None,
    ) -> Method:
        method = self._repository.get(method_id)
        if method is None:
            raise KeyError(f"Method not found: {method_id}")
        user = username or _username()
        self._document_control.obsolete(method, username=user, reason=reason)
        saved = self._repository.update(method)
        self._repository.add_audit_event(
            AuditEvent(
                method_id=saved.id,
                username=user,
                detail=f"DOCUMENT: OBSOLETE Rev {saved.revision_label}",
            )
        )
        return saved


class DeleteMethodUseCase:
    def __init__(self, repository: MethodRepository) -> None:
        self._repository = repository

    def execute(self, method_id: str) -> None:
        self._repository.delete(method_id)


class ListAuditEventsUseCase:
    def __init__(self, repository: MethodRepository) -> None:
        self._repository = repository

    def execute(self, method_id: str) -> list[AuditEvent]:
        return self._repository.list_audit_events(method_id)


class ExportMethodDossierUseCase:
    def __init__(
        self,
        repository: MethodRepository,
        pdf_exporter: MethodPdfExporter,
    ) -> None:
        self._repository = repository
        self._pdf_exporter = pdf_exporter

    def execute(self, method_id: str, path: Path | str) -> Path:
        method = self._repository.get(method_id)
        if method is None:
            raise KeyError(f"Method not found: {method_id}")
        events = self._repository.list_audit_events(method_id)
        return self._pdf_exporter.export(method, path, audit_events=events)
