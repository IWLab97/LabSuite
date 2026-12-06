"""Domain services for authorisation evaluation and monitoring."""

from __future__ import annotations

from datetime import date, timedelta
from uuid import uuid4

from pycompetence.domain.models import (
    Authorisation,
    AuthorisationStatus,
    CompetenceEvent,
    DocumentStatus,
    EventKind,
    MonitoringItem,
    MonitoringItemStatus,
    Person,
    TargetKind,
)


def _add_months(start: date, months: int) -> date:
    year = start.year + (start.month - 1 + months) // 12
    month = (start.month - 1 + months) % 12 + 1
    day = min(start.day, [31, 29 if year % 4 == 0 and (year % 100 != 0 or year % 400 == 0) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][month - 1])
    return date(year, month, day)


class AuthorisationService:
    """Evaluate competence gates, due dates and automatic suspension."""

    def __init__(self, *, today: date | None = None) -> None:
        self._today = today or date.today()

    def has_event(self, authorisation: Authorisation, kind: EventKind) -> bool:
        return any(event.kind is kind for event in authorisation.events)

    def can_authorise(self, authorisation: Authorisation) -> bool:
        if authorisation.document_status is not DocumentStatus.APPROVED:
            return False
        if authorisation.status is AuthorisationStatus.REVOKED:
            return False
        trained = self.has_event(authorisation, EventKind.TRAINING)
        if authorisation.target_kind is TargetKind.METHOD:
            return trained and self.has_event(authorisation, EventKind.DUPLICATE_TEST)
        observed = (
            self.has_event(authorisation, EventKind.DIRECT_OBSERVATION)
            or self.has_event(authorisation, EventKind.DUPLICATE_TEST)
            or self.has_event(authorisation, EventKind.COMPETENCE_REVIEW)
        )
        return trained and observed

    def last_anchor_date(self, authorisation: Authorisation) -> date | None:
        dated = [
            event.event_date
            for event in authorisation.events
            if event.event_date is not None
            and event.kind
            in (
                EventKind.COMPETENCE_REVIEW,
                EventKind.DUPLICATE_TEST,
                EventKind.DIRECT_OBSERVATION,
                EventKind.TRAINING,
                EventKind.REINSTATEMENT,
            )
        ]
        if dated:
            return max(dated)
        return authorisation.authorised_on

    def recompute_next_review_due(self, authorisation: Authorisation) -> None:
        months = authorisation.requalification_interval_months
        if months is None or months <= 0:
            authorisation.next_review_due = None
            return
        anchor = self.last_anchor_date(authorisation)
        if anchor is None:
            authorisation.next_review_due = None
            return
        authorisation.next_review_due = _add_months(anchor, months)

    def evaluate(self, authorisation: Authorisation) -> list[str]:
        """Update status from events/due dates. Return audit detail fragments."""
        details: list[str] = []
        previous = authorisation.status
        self.recompute_next_review_due(authorisation)

        if authorisation.status is AuthorisationStatus.REVOKED:
            return details

        if self.has_event(authorisation, EventKind.SUSPENSION) and not self.has_event(
            authorisation, EventKind.REINSTATEMENT
        ):
            # reinstate if a later REINSTATEMENT exists after last SUSPENSION
            last_suspension = max(
                (
                    e.event_date or date.min
                    for e in authorisation.events
                    if e.kind is EventKind.SUSPENSION
                ),
                default=date.min,
            )
            last_reinstatement = max(
                (
                    e.event_date or date.min
                    for e in authorisation.events
                    if e.kind is EventKind.REINSTATEMENT
                ),
                default=date.min,
            )
            if last_reinstatement <= last_suspension:
                if authorisation.status is not AuthorisationStatus.SUSPENDED:
                    authorisation.status = AuthorisationStatus.SUSPENDED
                    details.append(f"{authorisation.target_code}: suspended by event")
                return details

        due = authorisation.next_review_due
        if due is not None and due < self._today:
            if authorisation.status is AuthorisationStatus.AUTHORISED:
                authorisation.status = AuthorisationStatus.SUSPENDED
                authorisation.events.append(
                    CompetenceEvent(
                        id=str(uuid4()),
                        kind=EventKind.SUSPENSION,
                        event_date=self._today,
                        description="Automatic suspension — requalification overdue",
                        performed_by="system",
                        outcome="SUSPENDED",
                    )
                )
                details.append(
                    f"{authorisation.target_code}: {previous.value} → SUSPENDED (overdue)"
                )
            return details

        if self.can_authorise(authorisation):
            if authorisation.status in (
                AuthorisationStatus.IN_EVALUATION,
                AuthorisationStatus.SUSPENDED,
            ):
                # only auto-reauthorize from suspended if reinstatement/review present
                if authorisation.status is AuthorisationStatus.SUSPENDED:
                    if not (
                        self.has_event(authorisation, EventKind.REINSTATEMENT)
                        or self.has_event(authorisation, EventKind.COMPETENCE_REVIEW)
                    ):
                        return details
                authorisation.status = AuthorisationStatus.AUTHORISED
                if authorisation.authorised_on is None:
                    authorisation.authorised_on = self._today
                details.append(
                    f"{authorisation.target_code}: {previous.value} → AUTHORISED"
                )
        elif authorisation.status is AuthorisationStatus.AUTHORISED:
            authorisation.status = AuthorisationStatus.IN_EVALUATION
            details.append(
                f"{authorisation.target_code}: AUTHORISED → IN_EVALUATION (gate failed)"
            )

        return details

    def apply_to_person(self, person: Person) -> list[str]:
        details: list[str] = []
        for authorisation in person.authorisations:
            details.extend(self.evaluate(authorisation))
        return details


class MonitoringService:
    """Derive monitoring items from authorisation due dates."""

    def __init__(self, *, due_soon_days: int = 30, today: date | None = None) -> None:
        self._due_soon_days = due_soon_days
        self._today = today or date.today()
        self._auth = AuthorisationService(today=self._today)

    def evaluate(self, person: Person) -> list[MonitoringItem]:
        items: list[MonitoringItem] = []
        for auth in person.authorisations:
            self._auth.recompute_next_review_due(auth)
            if auth.next_review_due is None:
                continue
            label = auth.target_label or auth.target_code
            items.append(
                MonitoringItem(
                    source="requalification",
                    description=f"{auth.target_kind.value} {label}",
                    due_date=auth.next_review_due,
                    status=self._status_for(auth.next_review_due),
                    authorisation_id=auth.id,
                )
            )
            if auth.status is AuthorisationStatus.SUSPENDED:
                items.append(
                    MonitoringItem(
                        source="suspended",
                        description=f"Suspended: {label}",
                        due_date=auth.next_review_due,
                        status=MonitoringItemStatus.OVERDUE,
                        authorisation_id=auth.id,
                    )
                )
        return sorted(
            items,
            key=lambda item: (
                0 if item.status is MonitoringItemStatus.OVERDUE else
                1 if item.status is MonitoringItemStatus.DUE else 2,
                item.due_date or date.max,
                item.description,
            ),
        )

    def overall_status(self, person: Person) -> MonitoringItemStatus:
        items = self.evaluate(person)
        if not items:
            return MonitoringItemStatus.OK
        if any(item.status is MonitoringItemStatus.OVERDUE for item in items):
            return MonitoringItemStatus.OVERDUE
        if any(item.status is MonitoringItemStatus.DUE for item in items):
            return MonitoringItemStatus.DUE
        return MonitoringItemStatus.OK

    def suspended_count(self, person: Person) -> int:
        return sum(
            1
            for auth in person.authorisations
            if auth.status is AuthorisationStatus.SUSPENDED
        )

    def _status_for(self, due: date) -> MonitoringItemStatus:
        if due < self._today:
            return MonitoringItemStatus.OVERDUE
        if due <= self._today + timedelta(days=self._due_soon_days):
            return MonitoringItemStatus.DUE
        return MonitoringItemStatus.OK


class DocumentControlService:
    """Authorisation document control wrapping the shared workflow kernel."""

    def __init__(self) -> None:
        from pycommon.workflow import DocumentControlService as Shared

        self._shared = Shared()

    def submit_for_review(
        self, authorisation: Authorisation, *, username: str, reason: str
    ) -> None:
        self._shared.submit_for_review(
            authorisation, username=username, reason=reason
        )

    def approve(
        self, authorisation: Authorisation, *, username: str, comment: str = ""
    ) -> None:
        self._shared.approve(authorisation, username=username, comment=comment)
        if not authorisation.authorised_by:
            authorisation.authorised_by = username.strip() or username

    def reject_to_draft(
        self, authorisation: Authorisation, *, username: str, comment: str = ""
    ) -> None:
        self._shared.reject_to_draft(
            authorisation, username=username, comment=comment
        )

    def obsolete(
        self, authorisation: Authorisation, *, username: str, reason: str = ""
    ) -> None:
        self._shared.obsolete(authorisation, username=username, reason=reason)
        if authorisation.status is AuthorisationStatus.AUTHORISED:
            authorisation.status = AuthorisationStatus.REVOKED
