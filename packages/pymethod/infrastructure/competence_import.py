"""One-way import of PyCompetence authorisation projections into OperatorCompetence."""

from __future__ import annotations

from typing import Any

from pycommon.exchange import ExportEnvelope, ImportReport, validate_envelope
from pycommon.json_codec import parse_date
from pymethod.domain.models import OperatorCompetence
from pymethod.domain.repositories import MethodRepository

SOURCE_APP = "pycompetence"
SOURCE_FORMAT = "pycompetence-export-v1"


def _norm(value: str) -> str:
    return value.strip().casefold()


def apply_competence_projections(
    repository: MethodRepository,
    projections: list[dict[str, Any]],
) -> ImportReport:
    report = ImportReport()
    methods = repository.list()
    by_code = {_norm(method.code): method for method in methods if method.code}

    for projection in projections:
        try:
            method_code = str(projection.get("method_code") or "").strip()
            operator_name = str(projection.get("operator_name") or "").strip()
            if not method_code or not operator_name:
                report.skipped += 1
                report.errors.append("projection missing method_code or operator_name")
                continue
            method = by_code.get(_norm(method_code))
            if method is None:
                report.skipped += 1
                report.errors.append(f"no method with code {method_code!r}")
                continue

            trained = bool(projection.get("trained"))
            duplicate = bool(projection.get("duplicate_test_done"))
            authorised = bool(projection.get("authorised"))
            training_date = parse_date(projection.get("training_date"))
            duplicate_date = parse_date(projection.get("duplicate_test_date"))
            authorised_date = parse_date(projection.get("authorised_date"))

            existing = next(
                (
                    op
                    for op in method.operator_competences
                    if _norm(op.operator_name) == _norm(operator_name)
                ),
                None,
            )
            if existing is None:
                method.operator_competences.append(
                    OperatorCompetence(
                        operator_name=operator_name,
                        trained=trained,
                        training_date=training_date,
                        duplicate_test_done=duplicate,
                        duplicate_test_date=duplicate_date,
                        authorised=authorised,
                        authorised_date=authorised_date,
                        external_source=True,
                    )
                )
                repository.update(method)
                report.created += 1
            else:
                existing.trained = trained
                existing.training_date = training_date
                existing.duplicate_test_done = duplicate
                existing.duplicate_test_date = duplicate_date
                existing.authorised = authorised
                existing.authorised_date = authorised_date
                existing.external_source = True
                repository.update(method)
                report.updated += 1
            # refresh local cache after update
            refreshed = repository.get(method.id)
            if refreshed is not None:
                by_code[_norm(method.code)] = refreshed
        except Exception as exc:  # noqa: BLE001
            report.skipped += 1
            report.errors.append(str(exc))
    return report


def import_competence_envelope(
    repository: MethodRepository, envelope: ExportEnvelope
) -> ImportReport:
    validate_envelope(
        envelope.to_dict(),
        expected_app=SOURCE_APP,
        expected_format=SOURCE_FORMAT,
    )
    projections = envelope.extras.get("authorisation_projection") or []
    if not isinstance(projections, list):
        report = ImportReport()
        report.errors.append("extras.authorisation_projection missing or invalid")
        report.skipped = 1
        return report
    return apply_competence_projections(repository, projections)
