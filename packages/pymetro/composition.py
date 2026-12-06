"""Composition root — wire repositories, adapters, and use cases (no Qt)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from pycommon.package_exchange import PackageExchangeUseCase
from pycommon.paths import resolve_db_path
from pymetro.application.use_cases import (
    CreateEquipmentUseCase,
    DeleteEquipmentUseCase,
    ExportEquipmentDossierUseCase,
    GetEquipmentUseCase,
    ListAuditEventsUseCase,
    ListEquipmentUseCase,
    SaveEquipmentUseCase,
)
from pymetro.domain.services import MonitoringService
from pymetro.infrastructure.db import (
    APP_KEY,
    create_session_factory,
    init_db,
    make_engine,
)
from pymetro.infrastructure.export_adapters import PdfEquipmentExporter
from pymetro.infrastructure.impact_adapters import SqliteMethodImpactDiscoverer
from pymetro.infrastructure.package_exchange_adapters import SqlitePackageExchange
from pymetro.infrastructure.sqlite_repositories import SqliteEquipmentRepository


@dataclass(frozen=True)
class AppServices:
    db_path: Path
    repository: SqliteEquipmentRepository
    package_exchange: PackageExchangeUseCase
    list_equipment: ListEquipmentUseCase
    create_equipment: CreateEquipmentUseCase
    get_equipment: GetEquipmentUseCase
    save_equipment: SaveEquipmentUseCase
    delete_equipment: DeleteEquipmentUseCase
    list_audit_events: ListAuditEventsUseCase
    export_pdf: ExportEquipmentDossierUseCase


def build_repository(db_path: Path | str | None = None) -> SqliteEquipmentRepository:
    path = resolve_db_path(APP_KEY) if db_path is None else Path(db_path)
    engine = make_engine(path)
    engine = init_db(engine, path)
    return SqliteEquipmentRepository(create_session_factory(engine))


def build_services(db_path: Path | str | None = None) -> AppServices:
    path = resolve_db_path(APP_KEY) if db_path is None else Path(db_path)
    repository = build_repository(path)
    monitoring = MonitoringService(
        impact_discoverer=SqliteMethodImpactDiscoverer()
    )
    package_exchange = PackageExchangeUseCase(SqlitePackageExchange(repository))
    return AppServices(
        db_path=path,
        repository=repository,
        package_exchange=package_exchange,
        list_equipment=ListEquipmentUseCase(repository),
        create_equipment=CreateEquipmentUseCase(repository),
        get_equipment=GetEquipmentUseCase(repository),
        save_equipment=SaveEquipmentUseCase(repository, monitoring),
        delete_equipment=DeleteEquipmentUseCase(repository),
        list_audit_events=ListAuditEventsUseCase(repository),
        export_pdf=ExportEquipmentDossierUseCase(repository, PdfEquipmentExporter()),
    )
