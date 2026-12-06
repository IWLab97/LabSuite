"""PyMetro REST routes."""

from __future__ import annotations

import tempfile
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse

from pymetro.domain.models import EquipmentKind
from pymetro.domain.services import MonitoringService
from sidecar.dto import (
    CreateEquipmentRequest,
    EquipmentDto,
    EvaluateConfirmationRequest,
    EvaluateConfirmationResponse,
)
from sidecar.serializers import (
    audit_to_dto,
    dto_to_equipment,
    equipment_to_dto,
    equipment_to_summary,
    evaluate_confirmation_result,
)

router = APIRouter(prefix="/api/metro", tags=["metro"])


def _services(request: Request):
    return request.app.state.metro


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "module": "pymetro"}


@router.get("/equipment")
def list_equipment(request: Request):
    svc = _services(request)
    mon = MonitoringService()
    return [equipment_to_summary(eq, mon) for eq in svc.list_equipment.execute()]


@router.post("/equipment", status_code=201)
def create_equipment(body: CreateEquipmentRequest, request: Request):
    svc = _services(request)
    try:
        kind = EquipmentKind(body.kind)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid kind: {body.kind}") from exc
    try:
        created = svc.create_equipment.execute(
            name=body.name,
            kind=kind,
            unique_id=body.unique_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return equipment_to_dto(created)


@router.get("/equipment/{equipment_id}")
def get_equipment(equipment_id: str, request: Request):
    svc = _services(request)
    try:
        equipment = svc.get_equipment.execute(equipment_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return equipment_to_dto(equipment)


@router.put("/equipment/{equipment_id}")
def save_equipment(equipment_id: str, body: EquipmentDto, request: Request):
    svc = _services(request)
    if body.id and body.id != equipment_id:
        raise HTTPException(status_code=400, detail="Path id does not match body id")
    body.id = equipment_id
    try:
        existing = svc.get_equipment.execute(equipment_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    equipment = dto_to_equipment(body)
    equipment.created_at = existing.created_at
    try:
        saved = svc.save_equipment.execute(equipment)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return equipment_to_dto(saved)


@router.delete("/equipment/{equipment_id}", status_code=204)
def delete_equipment(equipment_id: str, request: Request):
    svc = _services(request)
    try:
        svc.get_equipment.execute(equipment_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    svc.delete_equipment.execute(equipment_id)
    return None


@router.get("/equipment/{equipment_id}/audit")
def list_audit(equipment_id: str, request: Request):
    svc = _services(request)
    try:
        svc.get_equipment.execute(equipment_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return [audit_to_dto(e) for e in svc.list_audit_events.execute(equipment_id)]


@router.get("/equipment/{equipment_id}/pdf")
def export_pdf(equipment_id: str, request: Request):
    svc = _services(request)
    try:
        svc.get_equipment.execute(equipment_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    tmp = Path(tempfile.gettempdir()) / f"iwlab97-metro-{equipment_id}.pdf"
    svc.export_pdf.execute(equipment_id, tmp)
    return FileResponse(
        path=tmp,
        media_type="application/pdf",
        filename=f"equipment-{equipment_id}.pdf",
    )


@router.post("/confirmations/evaluate")
def evaluate_confirmation(body: EvaluateConfirmationRequest) -> EvaluateConfirmationResponse:
    result = evaluate_confirmation_result(
        mpe_limit=body.mpe_limit,
        measured_error=body.measured_error,
        uncertainty=body.uncertainty,
        decision_rule=body.decision_rule,
        result=body.result,
    )
    return EvaluateConfirmationResponse(result=result)
