"""PDF export for method accreditation dossier."""

from __future__ import annotations

from pathlib import Path

from fpdf import FPDF

from pymethod.domain.models import AuditEvent, Method
from pymethod.domain.services import MonitoringService


def _safe(text: object) -> str:
    raw = "-" if text in (None, "") else str(text)
    return raw.encode("latin-1", errors="replace").decode("latin-1")


def export_method_to_pdf(
    method: Method,
    path: Path | str,
    *,
    audit_events: list[AuditEvent] | None = None,
) -> Path:
    target = Path(path)
    pdf = FPDF(orientation="P", format="A4")
    pdf.set_auto_page_break(auto=True, margin=14)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 10, _safe(f"PyMethod Dossier - {method.name}"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", size=10)

    def section(title: str) -> None:
        pdf.ln(3)
        pdf.set_x(pdf.l_margin)
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, _safe(title), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", size=10)

    def line(label: str, value: object) -> None:
        pdf.set_x(pdf.l_margin)
        text = _safe(f"{label}: {value if value not in (None, '') else '-'}")
        pdf.multi_cell(pdf.epw, 5, text)

    section("Overview")
    line("Code", method.code)
    line("Revision", method.revision_label)
    line("Document status", method.document_status.value)
    line("Change kind", method.change_kind.value)
    line("Change reason", method.change_reason)
    line("Submitted by", method.submitted_by)
    line("Type", method.method_type.value)
    line("Accreditation status", method.status.value)
    line("Matrix", method.matrix)
    line("Analyte / parameter", method.analyte)
    line("Measurement range", method.measurement_range)
    line("Customer need", method.customer_need)
    line("Suitability", method.suitability_notes)

    section("Approval register")
    if method.approvals:
        for approval in method.approvals:
            line(
                f"{approval.decided_at.isoformat(timespec='seconds')} "
                f"{approval.role.value}",
                f"{approval.username}: {approval.comment or '-'}",
            )
    else:
        line("Approvals", "None recorded")

    section("Validation / Verification")
    line("Mode", method.resolved_validation_mode().value)
    line("Notes", method.validation_notes)
    line("Decision rule", method.decision_rule)
    for param in method.validation_parameters:
        line(param.name, f"{param.value} {param.unit} {param.notes}".strip())

    section("Uncertainty")
    line("Combined u_c", method.combined_uncertainty)
    line("Expanded U", method.expanded_uncertainty)
    line("Coverage factor k", method.coverage_factor)
    line("Formula / notes", method.uncertainty_formula_notes)
    for component in method.uncertainty_components:
        line(
            f"Type {component.uncertainty_type.value}",
            f"{component.description}: {component.std_uncertainty} {component.unit}",
        )

    section("Procedure")
    for step in sorted(method.procedure_steps, key=lambda s: s.sort_order):
        line(f"{step.kind.value} {step.title}", step.body)

    section("Resources")
    for instrument in method.instruments:
        line(
            instrument.name,
            f"{instrument.purpose} | {instrument.identifier} | due {instrument.calibration_due}",
        )
    for op in method.operator_competences:
        line(
            op.operator_name,
            f"trained={op.trained} duplicate={op.duplicate_test_done} authorised={op.authorised}",
        )
    for env in method.environment_requirements:
        line(env.parameter, f"{env.limits_or_notes} | {env.control_method}")

    section("Quality")
    for crm in method.reference_materials:
        line(crm.name, f"lot={crm.lot} expiry={crm.expiry} u={crm.certificate_u}")
    for qc in method.qc_activities:
        line(qc.kind.value, f"{qc.description} next={qc.next_due}")
    for ilc in method.interlaboratory_comparisons:
        line(ilc.scheme, f"{ilc.event_date} {ilc.result}")

    section("Monitoring")
    for item in MonitoringService().evaluate(method):
        line(
            f"[{item.status.value}] {item.source}",
            f"{item.description} due={item.due_date}",
        )

    section("Accreditation")
    line("Notes", method.accreditation_notes)
    for check in method.accreditation_checks:
        line(check.code, f"{'DONE' if check.done else 'OPEN'} - {check.label}")

    if audit_events:
        section("Audit trail")
        for event in audit_events[:50]:
            line(
                event.timestamp.isoformat(timespec="seconds"),
                f"{event.username}: {event.detail}",
            )

    target.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(target))
    return target
