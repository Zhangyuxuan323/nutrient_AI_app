from pathlib import Path

from fastapi.testclient import TestClient
from foodtaste_api.database import build_session_factory
from foodtaste_api.main import create_app

from tests.helpers import authenticated_account


def test_profile_targets_and_allergen_safe_recommendations(tmp_path: Path) -> None:
    app = create_app(build_session_factory(f"sqlite:///{tmp_path / 'test.db'}"))
    with TestClient(app) as client:
        user_id, headers = authenticated_account(client)
        for barcode in ("5012345678900", "5012345678917"):
            response = client.post(
                "/api/v1/foods/resolve",
                json={"scheme": "ean_13", "value": barcode, "raw_value": barcode},
            )
            assert response.status_code == 200

        profile = client.put(
            f"/api/v1/profiles/{user_id}",
            headers=headers,
            json={
                "birth_year": 1990,
                "jurisdiction": "DEV",
                "allergies": [" Gluten ", "PEANUT", "peanut"],
                "dietary_restrictions": [],
                "taste_preferences": [],
                "goals": ["balanced_nutrition"],
                "consent_version": "dev-1",
            },
        )
        assert profile.status_code == 200
        assert profile.json()["allergies"] == ["gluten", "peanut"]
        persisted = client.get(f"/api/v1/profiles/{user_id}", headers=headers)
        assert persisted.status_code == 200
        assert persisted.json()["allergies"] == ["gluten", "peanut"]

        state = client.get(
            "/api/v1/nutrition/state",
            params={"user_id": user_id, "date": "2026-08-11"},
            headers=headers,
        )
        assert state.status_code == 200
        assert state.json()["guideline_version"] == "dev-1"
        states = {item["nutrient_code"]: item["state"] for item in state.json()["gaps"]}
        assert states == {"fiber": "deficit", "sodium": "within_target"}

        result = client.get(
            "/api/v1/recommendations",
            params={"user_id": user_id, "date": "2026-08-11"},
            headers=headers,
        )
        assert result.status_code == 200
        names = [item["name"] for item in result.json()["items"]]
        assert "Tomato Lentil Bowl" in names
        assert "Apple Cinnamon Oat Cup" not in names
        assert result.json()["items"][0]["reasons"][0]["code"] == "nutrient_deficit_fit"

        restricted_profile = profile.json()
        restricted_profile.pop("user_id")
        restricted_profile.pop("consented_at")
        restricted_profile["allergies"] = []
        restricted_profile["dietary_restrictions"] = ["vegan", "gluten-free"]
        assert client.put(
            f"/api/v1/profiles/{user_id}", headers=headers, json=restricted_profile
        ).status_code == 200
        restricted = client.get(
            "/api/v1/recommendations",
            params={"user_id": user_id, "date": "2026-08-11"},
            headers=headers,
        )
        assert [item["name"] for item in restricted.json()["items"]] == [
            "Tomato Lentil Bowl"
        ]
        assert client.get(
            f"/api/v1/profiles/{user_id}", headers=headers
        ).json()["dietary_restrictions"] == ["gluten_free", "vegan"]
