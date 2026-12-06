"""Composition root — wire repositories, adapters, and use cases (no Qt)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from pycommon.package_exchange import PackageExchangeUseCase
from pycommon.paths import resolve_db_path
from pymethod.application.competence_import import ImportCompetencesUseCase
from pymethod.application.use_cases import (
    ApproveMethodUseCase,
    CreateMethodRevisionUseCase,
    CreateMethodUseCase,
    DeleteMethodUseCase,
    ExportMethodDossierUseCase,
    GetMethodUseCase,
    ListAuditEventsUseCase,
    ListMethodsUseCase,
    ObsoleteMethodUseCase,
    RejectReviewUseCase,
    SaveMethodUseCase,
    SubmitForReviewUseCase,
)
from pymethod.domain.services import DocumentControlService, MonitoringService
from pymethod.infrastructure.competence_import_adapters import SqliteCompetenceImporter
from pymethod.infrastructure.db import (
    APP_KEY,
    create_session_factory,
    init_db,
    make_engine,
)
from pymethod.infrastructure.export_adapters import PdfMethodExporter
from pymethod.infrastructure.package_exchange_adapters import SqlitePackageExchange
from pymethod.infrastructure.sqlite_repositories import SqliteMethodRepository


@dataclass(frozen=True)
class AppServices:
    db_path: Path
    repository: SqliteMethodRepository
    package_exchange: PackageExchangeUseCase
    import_competences: ImportCompetencesUseCase
    list_methods: ListMethodsUseCase
    create_method: CreateMethodUseCase
    get_method: GetMethodUseCase
    save_method: SaveMethodUseCase
    delete_method: DeleteMethodUseCase
    list_audit_events: ListAuditEventsUseCase
    export_pdf: ExportMethodDossierUseCase
    submit_for_review: SubmitForReviewUseCase
    approve_method: ApproveMethodUseCase
    reject_review: RejectReviewUseCase
    create_revision: CreateMethodRevisionUseCase
    obsolete_method: ObsoleteMethodUseCase


def build_repository(db_path: Path | str | None = None) -> SqliteMethodRepository:
    path = resolve_db_path(APP_KEY) if db_path is None else Path(db_path)
    engine = make_engine(path)
    engine = init_db(engine, path)
    return SqliteMethodRepository(create_session_factory(engine))


def build_services(db_path: Path | str | None = None) -> AppServices:
    path = resolve_db_path(APP_KEY) if db_path is None else Path(db_path)
    repository = build_repository(path)
    monitoring = MonitoringService()
    document_control = DocumentControlService()
    package_exchange = PackageExchangeUseCase(SqlitePackageExchange(repository))
    return AppServices(
        db_path=path,
        repository=repository,
        package_exchange=package_exchange,
        import_competences=ImportCompetencesUseCase(
            SqliteCompetenceImporter(repository)
        ),
        list_methods=ListMethodsUseCase(repository),
        create_method=CreateMethodUseCase(repository),
        get_method=GetMethodUseCase(repository),
        save_method=SaveMethodUseCase(repository, monitoring, document_control),
        delete_method=DeleteMethodUseCase(repository),
        list_audit_events=ListAuditEventsUseCase(repository),
        export_pdf=ExportMethodDossierUseCase(repository, PdfMethodExporter()),
        submit_for_review=SubmitForReviewUseCase(repository, document_control),
        approve_method=ApproveMethodUseCase(repository, document_control),
        reject_review=RejectReviewUseCase(repository, document_control),
        create_revision=CreateMethodRevisionUseCase(repository, document_control),
        obsolete_method=ObsoleteMethodUseCase(repository, document_control),
    )
