"""Pydantic DTOs for PyMetro JSON API."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class CalibrationPointDto(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = ""
    nominal: str = ""
    error: str = ""
    expanded_uncertainty: str = ""
    coverage_factor: float = 2.0


class CalibrationRecordDto(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = ""
    certificate_ref: str = ""
    performed_on: date | None = None
    due_date: date | None = None
    provider: str = ""
    accreditation_number: str = ""
    certificate_path: str = ""
    notes: str = ""
    points: list[CalibrationPointDto] = Field(default_factory=list)


class ConfirmationDto(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = ""
    method_ref: str = ""
    intended_use: str = ""
    mpe_limit: str = ""
    measured_error: str = ""
    uncertainty: str = ""
    decision_rule: str = "|E|+U<=MPE"
    result: str = "CONFORMING"
    authorised_by: str = ""
    authorised_on: date | None = None
    limitations_notes: str = ""
    notes: str = ""


class TraceabilityDto(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = ""
    reference_standard: str = ""
    higher_body: str = ""
    chain_summary: str = ""
    notes: str = ""


class MaintenanceEventDto(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = ""
    kind: str = "PREVENTIVE"
    event_date: date | None = None
    description: str = ""
    performed_by: str = ""
    outcome: str = ""
    post_check_required: bool = False
    notes: str = ""


class OosImpactItemDto(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = ""
    method_id: str = ""
    method_code: str = ""
    method_name: str = ""
    instrument_id: str = ""
    match_key: str = ""
    review_status: str = "PENDING"
    notes: str = ""


class OutOfServiceEventDto(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = ""
    reason: str = ""
    isolated_on: date | None = None
    label_applied: bool = False
    software_blocked: bool = False
    impact_assessment: str = ""
    returned_on: date | None = None
    impact_items: list[OosImpactItemDto] = Field(default_factory=list)


class EquipmentSummaryDto(BaseModel):
    id: str
    name: str
    unique_id: str = ""
    kind: str
    status: str
    location: str = ""
    calibration_due: date | None = None
    next_maintenance_due: date | None = None
    monitor_status: str = "OK"


class EquipmentDto(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = ""
    name: str
    unique_id: str = ""
    kind: str = "INSTRUMENT"
    status: str = "IN_SERVICE"
    manufacturer: str = ""
    model: str = ""
    serial_number: str = ""
    location: str = ""
    intended_use: str = ""
    operating_manual_ref: str = ""
    seal_present: bool = False
    seal_id: str = ""
    calibration_due: date | None = None
    next_maintenance_due: date | None = None
    calibration_interval_months: int | None = None
    interval_method: str = ""
    proposed_interval_months: int | None = None
    drift_notes: str = ""
    created_at: datetime | None = None
    updated_at: datetime | None = None
    calibrations: list[CalibrationRecordDto] = Field(default_factory=list)
    confirmations: list[ConfirmationDto] = Field(default_factory=list)
    traceability: list[TraceabilityDto] = Field(default_factory=list)
    maintenance_events: list[MaintenanceEventDto] = Field(default_factory=list)
    oos_events: list[OutOfServiceEventDto] = Field(default_factory=list)
    monitor_status: str = "OK"
    monitoring: list[dict[str, Any]] = Field(default_factory=list)


class CreateEquipmentRequest(BaseModel):
    name: str
    kind: str = "INSTRUMENT"
    unique_id: str = ""


class AuditEventDto(BaseModel):
    id: str
    equipment_id: str
    username: str = ""
    action_type: str
    detail: str
    timestamp: datetime


class EvaluateConfirmationRequest(BaseModel):
    mpe_limit: str = ""
    measured_error: str = ""
    uncertainty: str = ""
    decision_rule: str = "|E|+U<=MPE"
    result: str = "CONFORMING"


class EvaluateConfirmationResponse(BaseModel):
    result: str
