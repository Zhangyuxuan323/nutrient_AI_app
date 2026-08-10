from pathlib import Path

from fastapi.testclient import TestClient
from foodtaste_api.database import build_session_factory
from foodtaste_api.main import create_app


def test_resolve_confirm_and_summarize(tmp_path: Path) -> None:
    app = create_app(build_session_factory(f"sqlite:///{tmp_path / 'test.db'}"))
    with TestClient(app) as client:
        resolved = client.post(
            "/api/v1/foods/resolve",
            json={"scheme": "ean_13", "value": "5012345678900", "raw_value": "5012345678900"},
        )
        assert resolved.status_code == 200
        food = resolved.json()
        assert food["source"] == "foodtaste_fixture"
        assert food["nutrients"][0]["basis"] == "per_100g"

        payload = {
            "user_id": "local-demo-user",
            "food_id": food["id"],
            "consumed_mass_g": "50",
            "consumed_on": "2026-08-11",
            "idempotency_key": "scan-session-001",
        }
        first = client.post("/api/v1/meal-items", json=payload)
        duplicate = client.post("/api/v1/meal-items", json=payload)
        assert first.status_code == 201
        assert duplicate.json()["id"] == first.json()["id"]

        summary = client.get(
            "/api/v1/nutrition/summary",
            params={"user_id": "local-demo-user", "date": "2026-08-11"},
        )
        assert summary.status_code == 200
        totals = {item["code"]: item["amount"] for item in summary.json()["totals"]}
        assert totals["energy_kcal"] == "186.000"
        assert totals["fiber"] == "4.200"
        assert summary.json()["calculation_version"] == "nutrition-v1"
