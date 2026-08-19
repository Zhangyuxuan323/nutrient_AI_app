from pathlib import Path

from fastapi.testclient import TestClient
from foodtaste_api.database import build_session_factory
from foodtaste_api.main import create_app
from tests.helpers import authenticated_account


def test_weekly_summary_normalizes_to_monday_and_aggregates_seven_days(tmp_path: Path) -> None:
    app = create_app(build_session_factory(f"sqlite:///{tmp_path / 'weekly.db'}"))
    with TestClient(app) as client:
        user_id, headers = authenticated_account(client, "weekly@example.com")
        food = client.post(
            "/api/v1/foods/resolve",
            json={
                "scheme": "ean_13",
                "value": "5012345678900",
                "raw_value": "5012345678900",
            },
        ).json()
        for index, consumed_on in enumerate(("2026-08-10", "2026-08-12")):
            response = client.post(
                "/api/v1/meal-items",
                headers=headers,
                json={
                    "user_id": user_id,
                    "food_id": food["id"],
                    "consumed_mass_g": "50",
                    "consumed_on": consumed_on,
                    "idempotency_key": f"weekly-entry-{index}",
                },
            )
            assert response.status_code == 201

        response = client.get(
            "/api/v1/nutrition/weekly-summary",
            headers=headers,
            params={"user_id": user_id, "week_of": "2026-08-13"},
        )
        assert response.status_code == 200
        summary = response.json()
        assert summary["week_start"] == "2026-08-10"
        assert len(summary["days"]) == 7
        assert summary["days"][1]["totals"] == []
        totals = {item["code"]: item["amount"] for item in summary["totals"]}
        assert totals["energy_kcal"] == "372.000"
        assert totals["fiber"] == "8.400"