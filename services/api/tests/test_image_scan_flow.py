from pathlib import Path

from fastapi.testclient import TestClient
from foodtaste_api.database import build_session_factory
from foodtaste_api.main import create_app
from foodtaste_api.models import MealItem, ScanConfirmation, ScanJob
from foodtaste_api.scanning.storage import LocalObjectStorage
from foodtaste_api.scanning.vision import FoodRecognitionProvider, VisionFoodResult
from sqlalchemy import select


def create_test_client(tmp_path: Path):  # type: ignore[no-untyped-def]
    session_factory = build_session_factory(f"sqlite:///{tmp_path / 'test.db'}")
    app = create_app(session_factory, LocalObjectStorage(tmp_path / "objects"))
    return TestClient(app), session_factory


def test_photo_apple_confirmation_creates_meal_and_summary(tmp_path: Path) -> None:
    client, session_factory = create_test_client(tmp_path)
    with client:
        response = client.post(
            "/api/v1/scans/images?user_id=local-demo-user",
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
            params={"user_id": "local-demo-user", "date": "2026-08-12"},
        )
        totals = {item["code"]: item["amount"] for item in summary.json()["totals"]}
        assert totals["energy_kcal"] == "88.400"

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
        job = client.post(
            "/api/v1/scans/images?user_id=user",
            files={"image": ("meal.jpg", b"image", "image/jpeg")},
        ).json()
        payload = {
            "food_id": job["food_candidates"][0]["food_id"],
            "consumed_mass_g": "100",
            "consumed_on": "2026-08-12",
            "idempotency_key": "photo-state-001",
        }
        assert client.post(f"/api/v1/scans/{job['id']}/confirm", json=payload).status_code == 201
        assert client.post(f"/api/v1/scans/{job['id']}/confirm", json=payload).status_code == 409


def test_cancelled_scan_cannot_be_confirmed_and_image_can_be_deleted(tmp_path: Path) -> None:
    client, _ = create_test_client(tmp_path)
    with client:
        job = client.post(
            "/api/v1/scans/images?user_id=user",
            files={"image": ("meal.jpg", b"image", "image/jpeg")},
        ).json()
        assert client.post(f"/api/v1/scans/{job['id']}/cancel").status_code == 204
        assert (
            client.post(
                f"/api/v1/scans/{job['id']}/confirm",
                json={
                    "food_id": job["food_candidates"][0]["food_id"],
                    "consumed_mass_g": "100",
                    "consumed_on": "2026-08-12",
                    "idempotency_key": "cancelled-photo-001",
                },
            ).status_code
            == 409
        )
        assert client.delete(f"/api/v1/scans/{job['id']}/image").status_code == 204
        assert not list((tmp_path / "objects" / "images").iterdir())


def test_saved_allergy_blocks_photo_confirmation(tmp_path: Path) -> None:
    client, _ = create_test_client(tmp_path)
    with client:
        client.put(
            "/api/v1/profiles/user",
            json={"allergies": ["peanut"], "consent_version": "dev-1"},
        )
        job = client.post(
            "/api/v1/scans/images?user_id=user",
            files={"image": ("meal.jpg", b"image", "image/jpeg")},
        ).json()
        peanut = client.get("/api/v1/foods/search", params={"query": "peanut"}).json()[0]
        blocked = client.post(
            f"/api/v1/scans/{job['id']}/confirm",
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

    def recognize(self, object_key: str) -> VisionFoodResult:
        raise RuntimeError("provider unavailable")


def test_failed_recognition_is_persisted_without_provider_details(tmp_path: Path) -> None:
    session_factory = build_session_factory(f"sqlite:///{tmp_path / 'failed.db'}")
    app = create_app(
        session_factory,
        LocalObjectStorage(tmp_path / "objects"),
        FailingRecognitionProvider(),
    )
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/scans/images?user_id=user",
            files={"image": ("meal.jpg", b"image", "image/jpeg")},
        )
        assert response.status_code == 502
        scan_id = response.json()["detail"]["scan_job_id"]
        stored = client.get(f"/api/v1/scans/{scan_id}")
        assert stored.json()["status"] == "failed"
        assert stored.json()["warnings"] == ["Food recognition could not be completed."]
