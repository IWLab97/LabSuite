"""PDF export for personnel competence dossier."""

from __future__ import annotations

from pathlib import Path

from fpdf import FPDF

from pycompetence.domain.models import AuditEvent, Person
from pycompetence.domain.services import MonitoringService


def _safe(text: object) -> str:
    raw = "-" if text in (None, "") else str(text)
    return raw.encode("latin-1", errors="replace").decode("latin-1")


def export_person_to_pdf(
    person: Person,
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
        _safe(f"PyCompetence Dossier - {person.full_name}"),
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
    line("Employee code", person.employee_code)
    line("Active", person.active)
    line("Department", person.department)
    line("Email", person.email)
    line("Notes", person.notes)

    section("Roles")
    for role in person.roles:
        line(
            role.title,
            f"{role.start_date} → {role.end_date or 'open'} | {role.responsibilities}",
        )

    section("Authorisations")
    for auth in person.authorisations:
        line(
            f"{auth.target_kind.value} {auth.target_code}",
            f"{auth.status.value} | doc={auth.document_status.value} | "
            f"due={auth.next_review_due} | by={auth.authorised_by}",
        )
        for event in auth.events:
            line(
                f"  {event.kind.value}",
                f"{event.event_date} | {event.description} | {event.outcome}",
            )

    section("Monitoring")
    for item in MonitoringService().evaluate(person):
        line(item.status.value, f"{item.description} due {item.due_date}")

    section("Audit")
    for event in audit_events or []:
        ts = event.timestamp
        if ts.tzinfo is not None:
            ts = ts.astimezone().replace(tzinfo=None)
        line(
            ts.strftime("%Y-%m-%d %H:%M"),
            f"{event.username} | {event.action_type.value} | {event.detail}",
        )

    target.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(target))
    return target
