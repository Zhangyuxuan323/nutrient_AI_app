from pathlib import Path

from fastapi.testclient import TestClient
from foodtaste_api.database import build_session_factory
from foodtaste_api.main import create_app
from foodtaste_api.models import MealItemRevision
from sqlalchemy import select

from tests.helpers import authenticated_account


def test_meal_item_mass_can_be_corrected_and_soft_deleted(tmp_path: Path) -> None:
    session_factory = build_session_factory(f"sqlite:///{tmp_path / 'corrections.db'}")
    app = create_app(session_factory)
    with TestClient(app) as client:
        user_id, headers = authenticated_account(client, "corrections@example.com")
        food = client.post(
            "/api/v1/foods/resolve",
            json={
                "scheme": "ean_13",
                "value": "5012345678900",
                "raw_value": "5012345678900",
            },
        ).json()
        created = client.post(
            "/api/v1/meal-items",
            headers=headers,
            json={
                "user_id": user_id,
                "food_id": food["id"],
                "consumed_mass_g": "100",
                "consumed_on": "2026-08-13",
                "idempotency_key": "correction-entry-001",
            },
        ).json()
        listed = client.get(
            "/api/v1/meal-items", headers=headers, params={"date": "2026-08-13"}
        )
        assert listed.json()[0]["food_name"] == "Apple Cinnamon Oat Cup"

        updated = client.patch(
            f"/api/v1/meal-items/{created['id']}",
            headers=headers,
            json={"consumed_mass_g": "50"},
        )
        assert updated.json()["consumed_mass_g"] == "50"
        summary = client.get(
            "/api/v1/nutrition/summary",
            headers=headers,
            params={"user_id": user_id, "date": "2026-08-13"},
        )
        assert {item["code"]: item["amount"] for item in summary.json()["totals"]}[
            "energy_kcal"
        ] == "186.000"

        assert client.delete(
            f"/api/v1/meal-items/{created['id']}", headers=headers
        ).status_code == 204
        assert client.get(
            "/api/v1/meal-items", headers=headers, params={"date": "2026-08-13"}
        ).json() == []
        summary = client.get(
            "/api/v1/nutrition/summary",
            headers=headers,
            params={"user_id": user_id, "date": "2026-08-13"},
        )
        assert summary.json()["totals"] == []

        with session_factory() as session:
            revisions = session.scalars(
                select(MealItemRevision).order_by(MealItemRevision.created_at)
            ).all()
            assert [revision.action for revision in revisions] == ["mass_updated", "deleted"]