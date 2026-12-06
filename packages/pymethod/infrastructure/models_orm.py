"""SQLAlchemy ORM models (infrastructure only)."""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class SchemaMetaRow(Base):
    __tablename__ = "schema_meta"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str] = mapped_column(String(64), nullable=False)


class MethodRow(Base):
    __tablename__ = "methods"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    method_type: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    code: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    rev_major: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    rev_minor: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    document_status: Mapped[str] = mapped_column(
        String(32), default="DRAFT", nullable=False
    )
    change_kind: Mapped[str] = mapped_column(
        String(32), default="TECHNICAL", nullable=False
    )
    change_reason: Mapped[str] = mapped_column(Text, default="", nullable=False)
    submitted_by: Mapped[str] = mapped_column(String(128), default="", nullable=False)
    suitability_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    matrix: Mapped[str] = mapped_column(Text, default="", nullable=False)
    analyte: Mapped[str] = mapped_column(Text, default="", nullable=False)
    measurement_range: Mapped[str] = mapped_column(Text, default="", nullable=False)
    customer_need: Mapped[str] = mapped_column(Text, default="", nullable=False)
    validation_mode: Mapped[str | None] = mapped_column(String(32), nullable=True)
    validation_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    decision_rule: Mapped[str] = mapped_column(Text, default="", nullable=False)
    uncertainty_formula_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    combined_uncertainty: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    expanded_uncertainty: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    coverage_factor: Mapped[float] = mapped_column(Float, default=2.0, nullable=False)
    accreditation_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    procedure_steps: Mapped[list[ProcedureStepRow]] = relationship(
        back_populates="method",
        cascade="all, delete-orphan",
        order_by="ProcedureStepRow.sort_order",
    )
    instruments: Mapped[list[InstrumentRow]] = relationship(
        back_populates="method", cascade="all, delete-orphan"
    )
    operator_competences: Mapped[list[OperatorCompetenceRow]] = relationship(
        back_populates="method", cascade="all, delete-orphan"
    )
    environment_requirements: Mapped[list[EnvironmentRequirementRow]] = relationship(
        back_populates="method", cascade="all, delete-orphan"
    )
    validation_parameters: Mapped[list[ValidationParameterRow]] = relationship(
        back_populates="method", cascade="all, delete-orphan"
    )
    uncertainty_components: Mapped[list[UncertaintyComponentRow]] = relationship(
        back_populates="method", cascade="all, delete-orphan"
    )
    reference_materials: Mapped[list[ReferenceMaterialRow]] = relationship(
        back_populates="method", cascade="all, delete-orphan"
    )
    qc_activities: Mapped[list[QualityControlActivityRow]] = relationship(
        back_populates="method", cascade="all, delete-orphan"
    )
    interlaboratory_comparisons: Mapped[list[InterlaboratoryComparisonRow]] = relationship(
        back_populates="method", cascade="all, delete-orphan"
    )
    monitoring_requirements: Mapped[list[MonitoringRequirementRow]] = relationship(
        back_populates="method", cascade="all, delete-orphan"
    )
    accreditation_checks: Mapped[list[AccreditationCheckItemRow]] = relationship(
        back_populates="method", cascade="all, delete-orphan"
    )
    approvals: Mapped[list[ApprovalRow]] = relationship(
        back_populates="method",
        cascade="all, delete-orphan",
        order_by="ApprovalRow.decided_at",
    )


class ProcedureStepRow(Base):
    __tablename__ = "procedure_steps"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    method_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("methods.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    body: Mapped[str] = mapped_column(Text, default="", nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    method: Mapped[MethodRow] = relationship(back_populates="procedure_steps")


class InstrumentRow(Base):
    __tablename__ = "instruments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    method_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("methods.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    purpose: Mapped[str] = mapped_column(Text, default="", nullable=False)
    identifier: Mapped[str] = mapped_column(String(128), default="", nullable=False)
    calibration_due: Mapped[date | None] = mapped_column(Date, nullable=True)
    method: Mapped[MethodRow] = relationship(back_populates="instruments")


class OperatorCompetenceRow(Base):
    __tablename__ = "operator_competences"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    method_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("methods.id", ondelete="CASCADE"), nullable=False
    )
    operator_name: Mapped[str] = mapped_column(String(255), nullable=False)
    trained: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    training_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    duplicate_test_done: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    duplicate_test_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    authorised: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    authorised_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    external_source: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    method: Mapped[MethodRow] = relationship(back_populates="operator_competences")


class EnvironmentRequirementRow(Base):
    __tablename__ = "environment_requirements"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    method_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("methods.id", ondelete="CASCADE"), nullable=False
    )
    parameter: Mapped[str] = mapped_column(String(255), nullable=False)
    limits_or_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    control_method: Mapped[str] = mapped_column(Text, default="", nullable=False)
    method: Mapped[MethodRow] = relationship(back_populates="environment_requirements")


class ValidationParameterRow(Base):
    __tablename__ = "validation_parameters"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    method_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("methods.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    value: Mapped[str] = mapped_column(Text, default="", nullable=False)
    unit: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    method: Mapped[MethodRow] = relationship(back_populates="validation_parameters")


class UncertaintyComponentRow(Base):
    __tablename__ = "uncertainty_components"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    method_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("methods.id", ondelete="CASCADE"), nullable=False
    )
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    uncertainty_type: Mapped[str] = mapped_column(String(8), nullable=False)
    std_uncertainty: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    unit: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    method: Mapped[MethodRow] = relationship(back_populates="uncertainty_components")


class ReferenceMaterialRow(Base):
    __tablename__ = "reference_materials"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    method_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("methods.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    lot: Mapped[str] = mapped_column(String(128), default="", nullable=False)
    expiry: Mapped[date | None] = mapped_column(Date, nullable=True)
    purity: Mapped[str] = mapped_column(String(128), default="", nullable=False)
    certificate_u: Mapped[str] = mapped_column(String(128), default="", nullable=False)
    purpose: Mapped[str] = mapped_column(Text, default="", nullable=False)
    method: Mapped[MethodRow] = relationship(back_populates="reference_materials")


class QualityControlActivityRow(Base):
    __tablename__ = "qc_activities"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    method_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("methods.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    frequency: Mapped[str] = mapped_column(String(128), default="", nullable=False)
    last_done: Mapped[date | None] = mapped_column(Date, nullable=True)
    next_due: Mapped[date | None] = mapped_column(Date, nullable=True)
    method: Mapped[MethodRow] = relationship(back_populates="qc_activities")


class InterlaboratoryComparisonRow(Base):
    __tablename__ = "interlaboratory_comparisons"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    method_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("methods.id", ondelete="CASCADE"), nullable=False
    )
    scheme: Mapped[str] = mapped_column(String(255), nullable=False)
    event_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    result: Mapped[str] = mapped_column(Text, default="", nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    method: Mapped[MethodRow] = relationship(back_populates="interlaboratory_comparisons")


class MonitoringRequirementRow(Base):
    __tablename__ = "monitoring_requirements"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    method_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("methods.id", ondelete="CASCADE"), nullable=False
    )
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    evidence_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    method: Mapped[MethodRow] = relationship(back_populates="monitoring_requirements")


class AccreditationCheckItemRow(Base):
    __tablename__ = "accreditation_checks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    method_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("methods.id", ondelete="CASCADE"), nullable=False
    )
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    label: Mapped[str] = mapped_column(String(255), nullable=False)
    done: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    method: Mapped[MethodRow] = relationship(back_populates="accreditation_checks")


class ApprovalRow(Base):
    __tablename__ = "approvals"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    method_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("methods.id", ondelete="CASCADE"), nullable=False
    )
    role: Mapped[str] = mapped_column(String(32), nullable=False)
    username: Mapped[str] = mapped_column(String(128), nullable=False)
    comment: Mapped[str] = mapped_column(Text, default="", nullable=False)
    decided_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    method: Mapped[MethodRow] = relationship(back_populates="approvals")


class AuditEventRow(Base):
    __tablename__ = "audit_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    method_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("methods.id", ondelete="CASCADE"), nullable=False
    )
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    username: Mapped[str] = mapped_column(String(128), default="", nullable=False)
    detail: Mapped[str] = mapped_column(Text, nullable=False)
