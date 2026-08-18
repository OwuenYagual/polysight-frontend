"""Verifica que /health y /models cumplen exactamente la forma de
polysight-frontend/src/api/schema.d.ts (ver docs/api-contract.md)."""

from __future__ import annotations


def test_health_matches_contract(client) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] in ("available", "degraded")
    assert body["mode"] in ("mock", "remote")
    assert set(body["services"].keys()) == {"classification", "segmentation"}
    for state in body["services"].values():
        assert state in ("available", "unavailable", "timeout", "invalid_response")


def test_models_matches_contract(client) -> None:
    response = client.get("/api/v1/models")
    assert response.status_code == 200
    body = response.json()
    assert body["mode"] == "mock"
    assert body["mock"] is True
    for task_key, expected_task in (("classification", "classification"), ("segmentation", "segmentation")):
        model = body[task_key]
        assert model["task"] == expected_task
        assert isinstance(model["id"], str) and model["id"]
        assert isinstance(model["limitations"], list) and model["limitations"]
