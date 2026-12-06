"""PDF export for PyQMS overview dossier."""

from __future__ import annotations

from pathlib import Path

from fpdf import FPDF

from pyqms.domain.models import AuditEvent, DueItem, QmsSnapshot


def _safe(text: object) -> str:
    raw = "-" if text in (None, "") else str(text)
    return raw.encode("latin-1", errors="replace").decode("latin-1")


def export_qms_overview_to_pdf(
    snapshot: QmsSnapshot,
    path: Path | str,
    *,
    due_items: list[DueItem] | None = None,
    audit_events: list[AuditEvent] | None = None,
) -> Path:
    target = Path(path)
    pdf = FPDF(orientation="P", format="A4")
    pdf.set_auto_page_break(auto=True, margin=14)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 10, "PyQMS Overview", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", size=10)

    def section(title: str) -> None:
        pdf.ln(3)
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, _safe(title), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", size=10)

    def line(label: str, value: object) -> None:
        pdf.multi_cell(pdf.epw, 5, _safe(f"{label}: {value if value not in (None, '') else '-'}"))

    section("Documents")
    for doc in snapshot.documents:
        line(doc.number or doc.id, f"{doc.title} | {doc.document_status.value} | rev {doc.rev_label()}")

    section("Quality events")
    for event in snapshot.events:
        line(event.number or event.id, f"{event.kind.value} | {event.status.value} | {event.title}")

    section("CAPA")
    for capa in snapshot.capas:
        line(capa.number or capa.id, f"{capa.kind.value} | {capa.status.value} | {capa.title}")

    section("Changes")
    for change in snapshot.changes:
        line(change.number or change.id, f"{change.status.value} | {change.title}")

    section("Complaints")
    for complaint in snapshot.complaints:
        line(complaint.number or complaint.id, f"{complaint.status.value} | {complaint.customer}")

    section("Audits")
    for audit in snapshot.audits:
        line(audit.number or audit.id, f"{audit.kind.value} | {audit.status.value} | findings={len(audit.findings)}")

    section("Management reviews")
    for review in snapshot.reviews:
        line(review.number or review.id, f"{review.status.value} | {review.period}")

    section("Indicators")
    for indicator in snapshot.indicators:
        line(indicator.number or indicator.id, f"{indicator.name} | due {indicator.next_due}")

    section("Risks / opportunities")
    for risk in snapshot.risks:
        line(risk.number or risk.id, f"{risk.kind.value} | {risk.status.value} | {risk.title}")

    section("Due items")
    for item in due_items or []:
        line(item.status.value, f"{item.description} due {item.due_date}")

    section("Audit trail")
    for event in (audit_events or [])[:80]:
        ts = event.timestamp
        if ts.tzinfo is not None:
            ts = ts.astimezone().replace(tzinfo=None)
        line(ts.strftime("%Y-%m-%d %H:%M"), f"{event.entity_type} | {event.detail}")

    target.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(target))
    return target
