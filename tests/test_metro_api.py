"""Smoke tests for PyMetro sidecar API."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from sidecar.main import create_app


@pytest.fixture()
def client(tmp_path: Path):
    app = create_app(tmp_path)
    with TestClient(app) as test_client:
        yield test_client


def test_health(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["suite"] == "iwlab97"


def test_equipment_crud(client: TestClient) -> None:
    created = client.post(
        "/api/metro/equipment",
        json={"name": "Test balance", "kind": "INSTRUMENT", "unique_id": "EQ-1"},
    )
    assert created.status_code == 201
    body = created.json()
    eq_id = body["id"]
    assert body["name"] == "Test balance"

    listed = client.get("/api/metro/equipment")
    assert listed.status_code == 200
    assert any(row["id"] == eq_id for row in listed.json())

    body["location"] = "Lab"
    body["confirmations"] = [
        {
            "id": "c1",
            "method_ref": "M1",
            "intended_use": "weigh",
            "mpe_limit": "1",
            "measured_error": "0.2",
            "uncertainty": "0.1",
            "decision_rule": "|E|+U<=MPE",
            "result": "CONFORMING",
            "authorised_by": "",
            "authorised_on": None,
            "limitations_notes": "",
            "notes": "",
        }
    ]
    saved = client.put(f"/api/metro/equipment/{eq_id}", json=body)
    assert saved.status_code == 200
    assert saved.json()["location"] == "Lab"

    evaluated = client.post(
        "/api/metro/confirmations/evaluate",
        json={
            "mpe_limit": "1",
            "measured_error": "0.2",
            "uncertainty": "0.1",
            "result": "NON_CONFORMING",
        },
    )
    assert evaluated.status_code == 200
    assert evaluated.json()["result"] == "CONFORMING"

    deleted = client.delete(f"/api/metro/equipment/{eq_id}")
    assert deleted.status_code == 204
