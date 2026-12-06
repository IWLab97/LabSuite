"""PDF export for equipment metrology dossier."""

from __future__ import annotations

from pathlib import Path

from fpdf import FPDF

from pymetro.domain.models import AuditEvent, Equipment
from pymetro.domain.services import MonitoringService


def _safe(text: object) -> str:
    raw = "-" if text in (None, "") else str(text)
    return raw.encode("latin-1", errors="replace").decode("latin-1")


def export_equipment_to_pdf(
    equipment: Equipment,
    path: Path | str,
    *,
    audit_events: list[AuditEvent] | None = None,
) -> Path:
    target = Path(path)
    pdf = FPDF(orientation="P", format="A4")
    pdf.set_auto_page_break(auto=True, margin=14)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(
        0,
        10,
        _safe(f"PyMetro Dossier - {equipment.name}"),
        new_x="LMARGIN",
        new_y="NEXT",
    )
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

    section("Identity")
    line("Unique ID", equipment.unique_id)
    line("Kind", equipment.kind.value)
    line("Status", equipment.status.value)
    line("Manufacturer", equipment.manufacturer)
    line("Model", equipment.model)
    line("Serial", equipment.serial_number)
    line("Location", equipment.location)
    line("Manual", equipment.operating_manual_ref)
    line("Intended use", equipment.intended_use)
    line("Seal", f"{equipment.seal_present} / {equipment.seal_id}")
    line("Calibration due", equipment.calibration_due)
    line("Maintenance due", equipment.next_maintenance_due)

    section("Calibration")
    for cal in equipment.calibrations:
        line(
            cal.certificate_ref or cal.id,
            f"{cal.provider} | LAT {cal.accreditation_number} | "
            f"{cal.performed_on} → due {cal.due_date}",
        )
        for point in cal.points:
            line(
                f"  point {point.nominal}",
                f"E={point.error} U={point.expanded_uncertainty} k={point.coverage_factor}",
            )

    section("Confirmation")
    for conf in equipment.confirmations:
        line(
            conf.method_ref or conf.id,
            f"{conf.result.value} | MPE={conf.mpe_limit} | "
            f"E={conf.measured_error} U={conf.uncertainty} | "
            f"by {conf.authorised_by} on {conf.authorised_on}",
        )

    section("Traceability")
    for tr in equipment.traceability:
        line(tr.reference_standard or tr.id, f"{tr.higher_body} | {tr.chain_summary}")

    section("Maintenance")
    for m in equipment.maintenance_events:
        line(
            m.kind.value,
            f"{m.event_date} | {m.description} | by {m.performed_by} | {m.outcome}",
        )

    section("Out of service")
    for oos in equipment.oos_events:
        line(
            str(oos.isolated_on),
            f"{oos.reason} | impact: {oos.impact_assessment} | "
            f"methods: {oos.impact_summary()}",
        )
        for item in oos.impact_items:
            line(
                item.method_code or item.method_id[:8],
                f"{item.method_name} | match={item.match_key} | "
                f"{item.review_status.value} | {item.notes}",
            )

    section("Intervals")
    line("Current months", equipment.calibration_interval_months)
    line("Method", equipment.interval_method)
    line("Proposed months", equipment.proposed_interval_months)
    line("Drift notes", equipment.drift_notes)

    section("Monitoring")
    for item in MonitoringService().evaluate(equipment):
        line(item.source, f"{item.description} | {item.due_date} | {item.status.value}")

    section("Audit")
    for event in audit_events or []:
        line(
            str(event.timestamp),
            f"{event.action_type.value} | {event.username} | {event.detail}",
        )

    pdf.output(str(target))
    return target
