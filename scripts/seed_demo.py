"""Seed a demo PyMetro database for local try-outs."""

from __future__ import annotations

import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "packages"))
sys.path.insert(0, str(ROOT))

from pycommon.paths import set_data_root
from pymetro.application.use_cases import CreateEquipmentUseCase, SaveEquipmentUseCase
from pymetro.composition import build_services
from pymetro.domain.models import (
    CalibrationPoint,
    CalibrationRecord,
    ConfirmationResult,
    EquipmentKind,
    MetrologicalConfirmation,
    TraceabilityRecord,
)
from pymetro.domain.services import ConfirmationService, MonitoringService


def main() -> None:
    data = ROOT / "data"
    set_data_root(data)
    svc = build_services()

    existing = svc.list_equipment.execute()
    if existing:
        print(f"Demo already has {len(existing)} equipment — skip seed.")
        return

    create = CreateEquipmentUseCase(svc.repository)
    save = SaveEquipmentUseCase(svc.repository, MonitoringService())
    confirm = ConfirmationService()

    balance = create.execute("Analytical balance", EquipmentKind.INSTRUMENT, "EQ-BAL-001")
    balance.manufacturer = "Mettler"
    balance.model = "XPE205"
    balance.serial_number = "SN-88421"
    balance.location = "Lab A"
    balance.intended_use = "Weighing for assay (±0.1 mg)"
    balance.calibration_interval_months = 12
    balance.interval_method = "Manufacturer recommendation + history"
    due = date.today() + timedelta(days=90)
    balance.calibrations.append(
        CalibrationRecord(
            certificate_ref="CAL-2026-014",
            performed_on=date.today() - timedelta(days=30),
            due_date=due,
            provider="Acme Metrology",
            accreditation_number="ACCR-17025-11",
            notes="As found / as left within MPE",
            points=[
                CalibrationPoint(nominal="100.0000 g", error="0.0001 g", expanded_uncertainty="0.0002 g"),
                CalibrationPoint(nominal="200.0000 g", error="-0.0002 g", expanded_uncertainty="0.0003 g"),
            ],
        )
    )
    conf = MetrologicalConfirmation(
        method_ref="SOP-WEIGH-01",
        intended_use=balance.intended_use,
        mpe_limit="0.001",
        measured_error="0.0002",
        uncertainty="0.0003",
        authorised_by="demo",
        authorised_on=date.today(),
    )
    confirm.apply_evaluation(conf)
    balance.confirmations.append(conf)
    balance.traceability.append(
        TraceabilityRecord(
            reference_standard="E2 mass set MS-12",
            higher_body="National Metrology Institute",
            chain_summary="Working standard → reference set → NMI",
        )
    )
    save.execute(balance)

    thermo = create.execute("Digital thermometer", EquipmentKind.INSTRUMENT, "EQ-TH-007")
    thermo.location = "Lab B"
    thermo.intended_use = "Incubator verification"
    thermo.calibration_due = date.today() - timedelta(days=5)
    thermo.calibrations.append(
        CalibrationRecord(
            certificate_ref="CAL-2025-901",
            performed_on=date.today() - timedelta(days=370),
            due_date=thermo.calibration_due,
            provider="TempCal Ltd",
        )
    )
    save.execute(thermo)

    crm = create.execute("CRM NaCl 0.1 mol/L", EquipmentKind.CRM, "CRM-NACL-01")
    crm.location = "Reagent fridge"
    crm.intended_use = "Titration calibration"
    save.execute(crm)

    print("Seeded 3 demo equipment records under", data)


if __name__ == "__main__":
    main()
