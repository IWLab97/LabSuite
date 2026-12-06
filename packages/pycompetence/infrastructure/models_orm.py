"""SQLAlchemy ORM models (infrastructure only)."""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class SchemaMetaRow(Base):
    __tablename__ = "schema_meta"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str] = mapped_column(String(64), nullable=False)


class PersonRow(Base):
    __tablename__ = "persons"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    employee_code: Mapped[str] = mapped_column(String(128), default="", nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    department: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    email: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    roles: Mapped[list[RoleAssignmentRow]] = relationship(
        back_populates="person", cascade="all, delete-orphan"
    )
    authorisations: Mapped[list[AuthorisationRow]] = relationship(
        back_populates="person", cascade="all, delete-orphan"
    )


class RoleAssignmentRow(Base):
    __tablename__ = "role_assignments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    person_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("persons.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    responsibilities: Mapped[str] = mapped_column(Text, default="", nullable=False)
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    person: Mapped[PersonRow] = relationship(back_populates="roles")


class AuthorisationRow(Base):
    __tablename__ = "authorisations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    person_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("persons.id", ondelete="CASCADE"), nullable=False
    )
    target_kind: Mapped[str] = mapped_column(String(32), nullable=False)
    target_code: Mapped[str] = mapped_column(String(128), nullable=False)
    target_label: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    document_status: Mapped[str] = mapped_column(String(32), nullable=False)
    submitted_by: Mapped[str] = mapped_column(String(128), default="", nullable=False)
    change_reason: Mapped[str] = mapped_column(Text, default="", nullable=False)
    requalification_interval_months: Mapped[int | None] = mapped_column(Integer, nullable=True)
    next_review_due: Mapped[date | None] = mapped_column(Date, nullable=True)
    authorised_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    authorised_by: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    person: Mapped[PersonRow] = relationship(back_populates="authorisations")
    events: Mapped[list[CompetenceEventRow]] = relationship(
        back_populates="authorisation", cascade="all, delete-orphan"
    )
    approvals: Mapped[list[AuthorisationApprovalRow]] = relationship(
        back_populates="authorisation",
        cascade="all, delete-orphan",
        order_by="AuthorisationApprovalRow.decided_at",
    )


class AuthorisationApprovalRow(Base):
    __tablename__ = "authorisation_approvals"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    authorisation_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("authorisations.id", ondelete="CASCADE"), nullable=False
    )
    role: Mapped[str] = mapped_column(String(32), nullable=False)
    username: Mapped[str] = mapped_column(String(128), nullable=False)
    comment: Mapped[str] = mapped_column(Text, default="", nullable=False)
    decided_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    authorisation: Mapped[AuthorisationRow] = relationship(back_populates="approvals")


class CompetenceEventRow(Base):
    __tablename__ = "competence_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    authorisation_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("authorisations.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    event_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    performed_by: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    outcome: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    attachment_path: Mapped[str] = mapped_column(String(512), default="", nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    authorisation: Mapped[AuthorisationRow] = relationship(back_populates="events")


class AuditEventRow(Base):
    __tablename__ = "audit_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    person_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    username: Mapped[str] = mapped_column(String(128), default="", nullable=False)
    action_type: Mapped[str] = mapped_column(String(32), default="UPDATE", nullable=False)
    detail: Mapped[str] = mapped_column(Text, nullable=False)
