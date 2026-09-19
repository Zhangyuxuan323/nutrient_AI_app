from pathlib import Path

from fastapi.testclient import TestClient
from foodtaste_api.database import build_session_factory
from foodtaste_api.main import create_app
from foodtaste_api.models import MealItem, ScanConfirmation, ScanJob
from foodtaste_api.scanning.storage import LocalObjectStorage
from foodtaste_api.scanning.vision import FoodRecognitionProvider, VisionFoodResult
from sqlalchemy import select

from tests.helpers import authenticated_account


def create_test_client(tmp_path: Path):  # type: ignore[no-untyped-def]
    session_factory = build_session_factory(f"sqlite:///{tmp_path / 'test.db'}")
    app = create_app(session_factory, LocalObjectStorage(tmp_path / "objects"))
    return TestClient(app), session_factory


def test_photo_apple_confirmation_creates_meal_and_summary(tmp_path: Path) -> None:
    client, session_factory = create_test_client(tmp_path)
    with client:
        user_id, headers = authenticated_account(client, "photo-apple@example.com")
        response = client.post(
            f"/api/v1/scans/images?user_id={user_id}",
            headers=headers,
            files={"image": ("meal.jpg", b"fixture-image", "image/jpeg")},
        )
        assert response.status_code == 201
        job = response.json()
        assert job["status"] == "awaiting_confirmation"
        assert job["recognition_provider"] == "foodtaste_development_fixture"
        assert job["food_candidates"][0]["label"] == "Apple"
        assert job["food_candidates"][0]["food_id"] is not None
        assert job["portion_g"] is None
        assert job["requires_confirmation"] is True
        assert job["model_version"] == "fixture-candidates-v2"

        confirmed = client.post(
            f"/api/v1/scans/{job['id']}/confirm",
            headers=headers,
            json={
                "food_id": job["food_candidates"][0]["food_id"],
                "consumed_mass_g": "170",
                "consumed_on": "2026-08-12",
                "idempotency_key": "photo-apple-001",
            },
        )
        assert confirmed.status_code == 201
        assert confirmed.json()["status"] == "confirmed"
        assert confirmed.json()["food"]["name"] == "Apple"

        summary = client.get(
            "/api/v1/nutrition/summary",
            params={"user_id": user_id, "date": "2026-08-12"},
            headers=headers,
        )
        totals = {item["code"]: item["amount"] for item in summary.json()["totals"]}
        # 170 g of Apple at 52.1 kcal/100 g. The reference stores 218 kJ and
        # derives kcal from it, so this is 218 / 4.184 rounded, not a round 52.
        assert totals["energy_kcal"] == "88.570"
        assert totals["energy_kj"] == "370.600"

        with session_factory() as session:
            persisted_scan = session.scalar(select(ScanJob))
            assert persisted_scan.status == "confirmed"
            assert persisted_scan.provider == "foodtaste_development_fixture"
            assert session.scalar(select(ScanConfirmation)).portion_g == 170
            assert session.scalar(select(MealItem)).food_id == job["food_candidates"][0]["food_id"]

        assert len(list((tmp_path / "objects" / "images").iterdir())) == 1


def test_scan_cannot_be_confirmed_twice(tmp_path: Path) -> None:
    client, _ = create_test_client(tmp_path)
    with client:
        user_id, headers = authenticated_account(client, "twice@example.com")
        job = client.post(
            f"/api/v1/scans/images?user_id={user_id}",
            headers=headers,
            files={"image": ("meal.jpg", b"image", "image/jpeg")},
        ).json()
        payload = {
            "food_id": job["food_candidates"][0]["food_id"],
            "consumed_mass_g": "100",
            "consumed_on": "2026-08-12",
            "idempotency_key": "photo-state-001",
        }
        first = client.post(
            f"/api/v1/scans/{job['id']}/confirm", json=payload, headers=headers
        )
        duplicate = client.post(
            f"/api/v1/scans/{job['id']}/confirm", json=payload, headers=headers
        )
        assert first.status_code == 201
        assert duplicate.status_code == 409


def test_cancelled_scan_cannot_be_confirmed_and_image_can_be_deleted(tmp_path: Path) -> None:
    client, _ = create_test_client(tmp_path)
    with client:
        user_id, headers = authenticated_account(client, "cancel@example.com")
        job = client.post(
            f"/api/v1/scans/images?user_id={user_id}",
            headers=headers,
            files={"image": ("meal.jpg", b"image", "image/jpeg")},
        ).json()
        assert client.post(f"/api/v1/scans/{job['id']}/cancel", headers=headers).status_code == 204
        assert (
            client.post(
                f"/api/v1/scans/{job['id']}/confirm",
                headers=headers,
                json={
                    "food_id": job["food_candidates"][0]["food_id"],
                    "consumed_mass_g": "100",
                    "consumed_on": "2026-08-12",
                    "idempotency_key": "cancelled-photo-001",
                },
            ).status_code
            == 409
        )
        assert client.delete(f"/api/v1/scans/{job['id']}/image", headers=headers).status_code == 204
        assert not list((tmp_path / "objects" / "images").iterdir())


def test_saved_allergy_blocks_photo_confirmation(tmp_path: Path) -> None:
    client, _ = create_test_client(tmp_path)
    with client:
        user_id, headers = authenticated_account(client, "allergy@example.com")
        client.put(
            f"/api/v1/profiles/{user_id}",
            headers=headers,
            json={"allergies": ["peanut"], "consent_version": "dev-1"},
        )
        job = client.post(
            f"/api/v1/scans/images?user_id={user_id}",
            headers=headers,
            files={"image": ("meal.jpg", b"image", "image/jpeg")},
        ).json()
        peanut = client.get("/api/v1/foods/search", params={"query": "peanut"}).json()[0]
        blocked = client.post(
            f"/api/v1/scans/{job['id']}/confirm",
            headers=headers,
            json={
                "food_id": peanut["id"],
                "consumed_mass_g": "30",
                "consumed_on": "2026-08-12",
                "idempotency_key": "photo-allergen-001",
            },
        )
        assert blocked.status_code == 409
        assert blocked.json()["detail"] == "This food conflicts with a saved allergy"


class FailingRecognitionProvider(FoodRecognitionProvider):
    name = "failing_test_provider"

    def recognize(self, image_content: bytes) -> VisionFoodResult:
        raise RuntimeError("provider unavailable")


def test_failed_recognition_is_persisted_without_provider_details(tmp_path: Path) -> None:
    session_factory = build_session_factory(f"sqlite:///{tmp_path / 'failed.db'}")
    app = create_app(
        session_factory,
        LocalObjectStorage(tmp_path / "objects"),
        FailingRecognitionProvider(),
    )
    with TestClient(app) as client:
        user_id, headers = authenticated_account(client, "failure@example.com")
        response = client.post(
            f"/api/v1/scans/images?user_id={user_id}",
            headers=headers,
            files={"image": ("meal.jpg", b"image", "image/jpeg")},
        )
        assert response.status_code == 502
        detail = response.json()["detail"]
        scan_id = detail["scan_job_id"]
        stored = client.get(f"/api/v1/scans/{scan_id}", headers=headers).json()
        assert stored["status"] == "failed"

        # A failure now says which *class* of failure it was, so a tester's 502
        # can be diagnosed without shell access. It still must not carry the
        # provider's own message, its URL, or the name of the upstream service -
        # the request line carries an API key as a query parameter.
        assert "RuntimeError" in detail["reason"]
        body = str(stored) + str(detail)
        assert "provider unavailable" not in body
        assert "failing_test_provider" not in detail["reason"]
        assert "http" not in detail["reason"].lower()
        assert stored["warnings"][0] == "Food recognition could not be completed."
