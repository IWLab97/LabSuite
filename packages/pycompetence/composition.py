"""Composition root — wire repositories, adapters, and use cases (no Qt)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from pycommon.package_exchange import PackageExchangeUseCase
from pycommon.paths import resolve_db_path
from pycompetence.application.use_cases import (
    ApproveAuthorisationUseCase,
    CreatePersonUseCase,
    DeletePersonUseCase,
    ExportPersonDossierUseCase,
    GetPersonUseCase,
    ListAuditEventsUseCase,
    ListPersonsUseCase,
    ObsoleteAuthorisationUseCase,
    RejectAuthorisationUseCase,
    SavePersonUseCase,
    SubmitAuthorisationUseCase,
)
from pycompetence.domain.services import AuthorisationService
from pycompetence.infrastructure.db import (
    APP_KEY,
    create_session_factory,
    init_db,
    make_engine,
)
from pycompetence.infrastructure.export_adapters import PdfPersonExporter
from pycompetence.infrastructure.package_exchange_adapters import SqlitePackageExchange
from pycompetence.infrastructure.sqlite_repositories import SqlitePersonRepository


@dataclass(frozen=True)
class AppServices:
    db_path: Path
    repository: SqlitePersonRepository
    package_exchange: PackageExchangeUseCase
    list_persons: ListPersonsUseCase
    create_person: CreatePersonUseCase
    get_person: GetPersonUseCase
    save_person: SavePersonUseCase
    delete_person: DeletePersonUseCase
    list_audit_events: ListAuditEventsUseCase
    export_pdf: ExportPersonDossierUseCase
    submit_authorisation: SubmitAuthorisationUseCase
    approve_authorisation: ApproveAuthorisationUseCase
    reject_authorisation: RejectAuthorisationUseCase
    obsolete_authorisation: ObsoleteAuthorisationUseCase


def build_repository(db_path: Path | str | None = None) -> SqlitePersonRepository:
    path = resolve_db_path(APP_KEY) if db_path is None else Path(db_path)
    engine = make_engine(path)
    engine = init_db(engine, path)
    return SqlitePersonRepository(create_session_factory(engine))


def build_services(db_path: Path | str | None = None) -> AppServices:
    path = resolve_db_path(APP_KEY) if db_path is None else Path(db_path)
    repository = build_repository(path)
    authorisation_service = AuthorisationService()
    package_exchange = PackageExchangeUseCase(SqlitePackageExchange(repository))
    return AppServices(
        db_path=path,
        repository=repository,
        package_exchange=package_exchange,
        list_persons=ListPersonsUseCase(repository),
        create_person=CreatePersonUseCase(repository),
        get_person=GetPersonUseCase(repository),
        save_person=SavePersonUseCase(repository, authorisation_service),
        delete_person=DeletePersonUseCase(repository),
        list_audit_events=ListAuditEventsUseCase(repository),
        export_pdf=ExportPersonDossierUseCase(repository, PdfPersonExporter()),
        submit_authorisation=SubmitAuthorisationUseCase(repository),
        approve_authorisation=ApproveAuthorisationUseCase(
            repository, authorisation_service=authorisation_service
        ),
        reject_authorisation=RejectAuthorisationUseCase(repository),
        obsolete_authorisation=ObsoleteAuthorisationUseCase(repository),
    )
