"""SQLAlchemy ORM models (infrastructure only)."""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class SchemaMetaRow(Base):
    __tablename__ = "schema_meta"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str] = mapped_column(String(64), nullable=False)


class EquipmentRow(Base):
    __tablename__ = "equipment"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    unique_id: Mapped[str] = mapped_column(String(128), default="", nullable=False)
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    manufacturer: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    model: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    serial_number: Mapped[str] = mapped_column(String(128), default="", nullable=False)
    location: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    intended_use: Mapped[str] = mapped_column(Text, default="", nullable=False)
    operating_manual_ref: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    seal_present: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    seal_id: Mapped[str] = mapped_column(String(128), default="", nullable=False)
    calibration_due: Mapped[date | None] = mapped_column(Date, nullable=True)
    next_maintenance_due: Mapped[date | None] = mapped_column(Date, nullable=True)
    calibration_interval_months: Mapped[int | None] = mapped_column(Integer, nullable=True)
    interval_method: Mapped[str] = mapped_column(String(128), default="", nullable=False)
    proposed_interval_months: Mapped[int | None] = mapped_column(Integer, nullable=True)
    drift_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    calibrations: Mapped[list[CalibrationRow]] = relationship(
        back_populates="equipment", cascade="all, delete-orphan"
    )
    confirmations: Mapped[list[ConfirmationRow]] = relationship(
        back_populates="equipment", cascade="all, delete-orphan"
    )
    traceability_records: Mapped[list[TraceabilityRow]] = relationship(
        back_populates="equipment", cascade="all, delete-orphan"
    )
    maintenance_events: Mapped[list[MaintenanceEventRow]] = relationship(
        back_populates="equipment", cascade="all, delete-orphan"
    )
    oos_events: Mapped[list[OutOfServiceEventRow]] = relationship(
        back_populates="equipment", cascade="all, delete-orphan"
    )


class CalibrationRow(Base):
    __tablename__ = "calibrations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    equipment_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("equipment.id", ondelete="CASCADE"), nullable=False
    )
    certificate_ref: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    performed_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    provider: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    accreditation_number: Mapped[str] = mapped_column(String(128), default="", nullable=False)
    certificate_path: Mapped[str] = mapped_column(String(512), default="", nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    equipment: Mapped[EquipmentRow] = relationship(back_populates="calibrations")
    points: Mapped[list[CalibrationPointRow]] = relationship(
        back_populates="calibration", cascade="all, delete-orphan"
    )


class CalibrationPointRow(Base):
    __tablename__ = "calibration_points"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    calibration_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("calibrations.id", ondelete="CASCADE"), nullable=False
    )
    nominal: Mapped[str] = mapped_column(String(128), default="", nullable=False)
    error: Mapped[str] = mapped_column(String(128), default="", nullable=False)
    expanded_uncertainty: Mapped[str] = mapped_column(String(128), default="", nullable=False)
    coverage_factor: Mapped[float] = mapped_column(Float, default=2.0, nullable=False)
    calibration: Mapped[CalibrationRow] = relationship(back_populates="points")


class ConfirmationRow(Base):
    __tablename__ = "confirmations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    equipment_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("equipment.id", ondelete="CASCADE"), nullable=False
    )
    method_ref: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    intended_use: Mapped[str] = mapped_column(Text, default="", nullable=False)
    mpe_limit: Mapped[str] = mapped_column(String(128), default="", nullable=False)
    measured_error: Mapped[str] = mapped_column(String(128), default="", nullable=False)
    uncertainty: Mapped[str] = mapped_column(String(128), default="", nullable=False)
    decision_rule: Mapped[str] = mapped_column(String(128), default="", nullable=False)
    result: Mapped[str] = mapped_column(String(64), nullable=False)
    authorised_by: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    authorised_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    limitations_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    equipment: Mapped[EquipmentRow] = relationship(back_populates="confirmations")


class TraceabilityRow(Base):
    __tablename__ = "traceability_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    equipment_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("equipment.id", ondelete="CASCADE"), nullable=False
    )
    reference_standard: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    higher_body: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    chain_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    equipment: Mapped[EquipmentRow] = relationship(back_populates="traceability_records")


class MaintenanceEventRow(Base):
    __tablename__ = "maintenance_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    equipment_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("equipment.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    event_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    performed_by: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    outcome: Mapped[str] = mapped_column(Text, default="", nullable=False)
    post_check_required: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    equipment: Mapped[EquipmentRow] = relationship(back_populates="maintenance_events")


class OutOfServiceEventRow(Base):
    __tablename__ = "oos_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    equipment_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("equipment.id", ondelete="CASCADE"), nullable=False
    )
    reason: Mapped[str] = mapped_column(Text, default="", nullable=False)
    isolated_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    label_applied: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    software_blocked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    impact_assessment: Mapped[str] = mapped_column(Text, default="", nullable=False)
    returned_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    equipment: Mapped[EquipmentRow] = relationship(back_populates="oos_events")
    impact_items: Mapped[list[OosImpactItemRow]] = relationship(
        back_populates="oos_event",
        cascade="all, delete-orphan",
    )


class OosImpactItemRow(Base):
    __tablename__ = "oos_impact_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    oos_event_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("oos_events.id", ondelete="CASCADE"), nullable=False
    )
    method_id: Mapped[str] = mapped_column(String(36), default="", nullable=False)
    method_code: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    method_name: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    instrument_id: Mapped[str] = mapped_column(String(36), default="", nullable=False)
    match_key: Mapped[str] = mapped_column(String(128), default="", nullable=False)
    review_status: Mapped[str] = mapped_column(String(32), default="PENDING", nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    oos_event: Mapped[OutOfServiceEventRow] = relationship(back_populates="impact_items")


class AuditEventRow(Base):
    __tablename__ = "audit_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    equipment_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("equipment.id", ondelete="CASCADE"), nullable=False
    )
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    username: Mapped[str] = mapped_column(String(128), default="", nullable=False)
    action_type: Mapped[str] = mapped_column(String(32), default="UPDATE", nullable=False)
    detail: Mapped[str] = mapped_column(Text, nullable=False)
