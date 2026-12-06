"""Composition root — wire repositories, adapters, and use cases (no Qt)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from pycommon.package_exchange import PackageExchangeUseCase
from pycommon.paths import resolve_db_path
from pyqms.application.use_cases import (
    CloseEventUseCase,
    DeleteAuditUseCase,
    DeleteCapaUseCase,
    DeleteChangeUseCase,
    DeleteComplaintUseCase,
    DeleteDocumentUseCase,
    DeleteEventUseCase,
    DeleteIndicatorUseCase,
    DeleteReviewUseCase,
    DeleteRiskUseCase,
    DocumentWorkflowUseCase,
    ExportOverviewPdfUseCase,
    GetDueItemsUseCase,
    GetOpenCountsUseCase,
    GetSnapshotUseCase,
    ListAuditTrailUseCase,
    SaveAuditUseCase,
    SaveCapaUseCase,
    SaveChangeUseCase,
    SaveComplaintUseCase,
    SaveDocumentUseCase,
    SaveEventUseCase,
    SaveIndicatorUseCase,
    SaveReviewUseCase,
    SaveRiskUseCase,
)
from pyqms.infrastructure.db import APP_KEY, create_session_factory, init_db, make_engine
from pyqms.infrastructure.export_adapters import PdfQmsOverviewExporter
from pyqms.infrastructure.package_exchange_adapters import SqlitePackageExchange
from pyqms.infrastructure.sqlite_repositories import SqliteQmsRepository


@dataclass(frozen=True)
class AppServices:
    db_path: Path
    repository: SqliteQmsRepository
    package_exchange: PackageExchangeUseCase
    get_snapshot: GetSnapshotUseCase
    get_due: GetDueItemsUseCase
    get_counts: GetOpenCountsUseCase
    list_trail: ListAuditTrailUseCase
    save_document: SaveDocumentUseCase
    delete_document: DeleteDocumentUseCase
    document_workflow: DocumentWorkflowUseCase
    save_event: SaveEventUseCase
    delete_event: DeleteEventUseCase
    close_event: CloseEventUseCase
    save_capa: SaveCapaUseCase
    delete_capa: DeleteCapaUseCase
    save_change: SaveChangeUseCase
    delete_change: DeleteChangeUseCase
    save_complaint: SaveComplaintUseCase
    delete_complaint: DeleteComplaintUseCase
    save_audit: SaveAuditUseCase
    delete_audit: DeleteAuditUseCase
    save_review: SaveReviewUseCase
    delete_review: DeleteReviewUseCase
    save_indicator: SaveIndicatorUseCase
    delete_indicator: DeleteIndicatorUseCase
    save_risk: SaveRiskUseCase
    delete_risk: DeleteRiskUseCase
    export_pdf: ExportOverviewPdfUseCase


def build_repository(db_path: Path | str | None = None) -> SqliteQmsRepository:
    path = resolve_db_path(APP_KEY) if db_path is None else Path(db_path)
    engine = make_engine(path)
    engine = init_db(engine, path)
    return SqliteQmsRepository(create_session_factory(engine))


def build_services(db_path: Path | str | None = None) -> AppServices:
    path = resolve_db_path(APP_KEY) if db_path is None else Path(db_path)
    repository = build_repository(path)
    package_exchange = PackageExchangeUseCase(SqlitePackageExchange(repository))
    return AppServices(
        db_path=path,
        repository=repository,
        package_exchange=package_exchange,
        get_snapshot=GetSnapshotUseCase(repository),
        get_due=GetDueItemsUseCase(repository),
        get_counts=GetOpenCountsUseCase(repository),
        list_trail=ListAuditTrailUseCase(repository),
        save_document=SaveDocumentUseCase(repository),
        delete_document=DeleteDocumentUseCase(repository),
        document_workflow=DocumentWorkflowUseCase(repository),
        save_event=SaveEventUseCase(repository),
        delete_event=DeleteEventUseCase(repository),
        close_event=CloseEventUseCase(repository),
        save_capa=SaveCapaUseCase(repository),
        delete_capa=DeleteCapaUseCase(repository),
        save_change=SaveChangeUseCase(repository),
        delete_change=DeleteChangeUseCase(repository),
        save_complaint=SaveComplaintUseCase(repository),
        delete_complaint=DeleteComplaintUseCase(repository),
        save_audit=SaveAuditUseCase(repository),
        delete_audit=DeleteAuditUseCase(repository),
        save_review=SaveReviewUseCase(repository),
        delete_review=DeleteReviewUseCase(repository),
        save_indicator=SaveIndicatorUseCase(repository),
        delete_indicator=DeleteIndicatorUseCase(repository),
        save_risk=SaveRiskUseCase(repository),
        delete_risk=DeleteRiskUseCase(repository),
        export_pdf=ExportOverviewPdfUseCase(repository, PdfQmsOverviewExporter()),
    )
