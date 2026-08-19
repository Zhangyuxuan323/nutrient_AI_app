from decimal import Decimal
from pathlib import Path

from fastapi.testclient import TestClient
from foodtaste_api.database import build_session_factory
from foodtaste_api.main import create_app
from foodtaste_api.models import MealItem, PortionBenchmark
from foodtaste_api.portioning.benchmark import evaluate_observation, summarize_observations
from foodtaste_api.scanning.storage import LocalObjectStorage
from sqlalchemy import func, select
from tests.helpers import authenticated_account


def test_metrics_compute_mae_and_mape() -> None:
    metrics = evaluate_observation(Decimal("150"), Decimal("120"))
    assert metrics.absolute_error_g == Decimal("30.000000")
    assert metrics.absolute_percent_error == Decimal("25.000000")

    report = summarize_observations(
        [(Decimal("150"), Decimal("120")), (Decimal("90"), Decimal("100"))]
    )
    assert report.sample_count == 2
    assert report.mean_absolute_error_g == Decimal("20.000000")
    assert report.mean_absolute_percent_error == Decimal("17.500000")


def test_benchmark_is_persisted_without_writing_meal_ledger(tmp_path: Path) -> None:
    session_factory = build_session_factory(f"sqlite:///{tmp_path / 'portion.db'}")
    app = create_app(session_factory, LocalObjectStorage(tmp_path / "objects"))
    with TestClient(app) as client:
        user_id, headers = authenticated_account(client, "portion@example.com")
        scan = client.post(
            f"/api/v1/scans/images?user_id={user_id}",
            headers=headers,
            files={"image": ("meal.jpg", b"fixture-image", "image/jpeg")},
        ).json()
        food_id = scan["food_candidates"][0]["food_id"]
        response = client.post(
            f"/api/v1/scans/{scan['id']}/portion-benchmarks",
            headers=headers,
            json={
                "food_id": food_id,
                "actual_mass_g": "120",
                "estimated_mass_g": "150",
                "estimation_method": "guided_multi_view",
                "confidence": "0.72",
                "frame_count": 3,
                "has_reference_object": False,
            },
        )
        assert response.status_code == 201
        assert response.json()["absolute_error_g"] == "30.000000"
        assert response.json()["absolute_percent_error"] == "25.000000"
        assert response.json()["research_only"] is True

        report = client.get(
            "/api/v1/portion-benchmarks/report",
            params={"estimation_method": "guided_multi_view"},
            headers=headers,
        )
        assert report.json() == {
            "sample_count": 1,
            "mean_absolute_error_g": "30.000000",
            "mean_absolute_percent_error": "25.000000",
            "estimation_method": "guided_multi_view",
            "research_only": True,
        }

        with session_factory() as session:
            assert session.scalar(select(func.count()).select_from(PortionBenchmark)) == 1
            assert session.scalar(select(func.count()).select_from(MealItem)) == 0


def test_benchmark_report_is_scoped_to_authenticated_account(tmp_path: Path) -> None:
    session_factory = build_session_factory(f"sqlite:///{tmp_path / 'portion-scope.db'}")
    app = create_app(session_factory, LocalObjectStorage(tmp_path / "objects"))
    with TestClient(app) as client:
        first_id, first_headers = authenticated_account(client, "first-portion@example.com")
        _, second_headers = authenticated_account(client, "second-portion@example.com")
        scan = client.post(
            f"/api/v1/scans/images?user_id={first_id}",
            headers=first_headers,
            files={"image": ("meal.jpg", b"fixture-image", "image/jpeg")},
        ).json()
        client.post(
            f"/api/v1/scans/{scan['id']}/portion-benchmarks",
            headers=first_headers,
            json={
                "food_id": scan["food_candidates"][0]["food_id"],
                "actual_mass_g": "100",
                "estimated_mass_g": "110",
                "estimation_method": "depth",
                "confidence": "0.8",
                "frame_count": 1,
            },
        )
        first_report = client.get("/api/v1/portion-benchmarks/report", headers=first_headers)
        second_report = client.get("/api/v1/portion-benchmarks/report", headers=second_headers)
        assert first_report.json()["sample_count"] == 1
        assert second_report.json()["sample_count"] == 0