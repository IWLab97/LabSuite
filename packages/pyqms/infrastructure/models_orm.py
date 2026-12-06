"""SQLAlchemy ORM models for PyQMS."""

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


class ControlledDocumentRow(Base):
    __tablename__ = "controlled_documents"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    number: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    doc_type: Mapped[str] = mapped_column(String(32), nullable=False)
    rev_major: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    rev_minor: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    document_status: Mapped[str] = mapped_column(String(32), nullable=False)
    owner: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    effective_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    review_due: Mapped[date | None] = mapped_column(Date, nullable=True)
    attachment_path: Mapped[str] = mapped_column(String(512), default="", nullable=False)
    related_refs: Mapped[str] = mapped_column(Text, default="", nullable=False)
    change_reason: Mapped[str] = mapped_column(Text, default="", nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class QualityEventRow(Base):
    __tablename__ = "quality_events"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    number: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    source: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    severity: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    opened_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    closed_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    related_refs: Mapped[str] = mapped_column(Text, default="", nullable=False)
    capa_id: Mapped[str] = mapped_column(String(36), default="", nullable=False)
    requires_capa: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class CapaRow(Base):
    __tablename__ = "capas"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    number: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    linked_event_id: Mapped[str] = mapped_column(String(36), default="", nullable=False)
    root_cause: Mapped[str] = mapped_column(Text, default="", nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    effectiveness_check_due: Mapped[date | None] = mapped_column(Date, nullable=True)
    effectiveness_result: Mapped[str] = mapped_column(Text, default="", nullable=False)
    related_refs: Mapped[str] = mapped_column(Text, default="", nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    actions: Mapped[list[CapaActionRow]] = relationship(
        back_populates="capa", cascade="all, delete-orphan"
    )


class CapaActionRow(Base):
    __tablename__ = "capa_actions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    capa_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("capas.id", ondelete="CASCADE"), nullable=False
    )
    description: Mapped[str] = mapped_column(Text, nullable=False)
    owner: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    completed_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    capa: Mapped[CapaRow] = relationship(back_populates="actions")


class ChangeRequestRow(Base):
    __tablename__ = "change_requests"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    number: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    proposed_by: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    proposed_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    impact_method: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    impact_equipment: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    impact_document: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    impact_personnel: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    impact_standard: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    impact_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    related_refs: Mapped[str] = mapped_column(Text, default="", nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class ComplaintRow(Base):
    __tablename__ = "complaints"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    number: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    customer: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    received_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    linked_event_id: Mapped[str] = mapped_column(String(36), default="", nullable=False)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class AuditRecordRow(Base):
    __tablename__ = "audit_records"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    number: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    scope: Mapped[str] = mapped_column(Text, default="", nullable=False)
    auditors: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    planned_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    performed_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    related_refs: Mapped[str] = mapped_column(Text, default="", nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    findings: Mapped[list[AuditFindingRow]] = relationship(
        back_populates="audit", cascade="all, delete-orphan"
    )


class AuditFindingRow(Base):
    __tablename__ = "audit_findings"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    audit_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("audit_records.id", ondelete="CASCADE"), nullable=False
    )
    classification: Mapped[str] = mapped_column(String(32), nullable=False)
    text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    clause_ref: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    linked_event_id: Mapped[str] = mapped_column(String(36), default="", nullable=False)
    audit: Mapped[AuditRecordRow] = relationship(back_populates="findings")


class ManagementReviewRow(Base):
    __tablename__ = "management_reviews"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    number: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    period: Mapped[str] = mapped_column(String(128), default="", nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    held_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    inputs_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    outputs_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    actions_due: Mapped[date | None] = mapped_column(Date, nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class QualityIndicatorRow(Base):
    __tablename__ = "quality_indicators"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    number: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    unit: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    target: Mapped[str] = mapped_column(String(128), default="", nullable=False)
    frequency: Mapped[str] = mapped_column(String(32), nullable=False)
    next_due: Mapped[date | None] = mapped_column(Date, nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    readings: Mapped[list[IndicatorReadingRow]] = relationship(
        back_populates="indicator", cascade="all, delete-orphan"
    )


class IndicatorReadingRow(Base):
    __tablename__ = "indicator_readings"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    indicator_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("quality_indicators.id", ondelete="CASCADE"), nullable=False
    )
    reading_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    value: Mapped[str] = mapped_column(String(128), default="", nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    indicator: Mapped[QualityIndicatorRow] = relationship(back_populates="readings")


class RiskOpportunityRow(Base):
    __tablename__ = "risk_opportunities"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    number: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    related_refs: Mapped[str] = mapped_column(Text, default="", nullable=False)
    actions: Mapped[str] = mapped_column(Text, default="", nullable=False)
    review_due: Mapped[date | None] = mapped_column(Date, nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class AuditEventRow(Base):
    __tablename__ = "audit_events"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    entity_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    username: Mapped[str] = mapped_column(String(128), default="", nullable=False)
    action_type: Mapped[str] = mapped_column(String(32), default="UPDATE", nullable=False)
    detail: Mapped[str] = mapped_column(Text, nullable=False)
