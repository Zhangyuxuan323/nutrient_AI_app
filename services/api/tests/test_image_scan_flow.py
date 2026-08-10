from pathlib import Path

from fastapi.testclient import TestClient
from foodtaste_api.database import build_session_factory
from foodtaste_api.main import create_app
from foodtaste_api.scanning.storage import LocalObjectStorage


def test_image_scan_is_persisted_but_requires_confirmation(tmp_path: Path) -> None:
    app = create_app(
        build_session_factory(f"sqlite:///{tmp_path / 'test.db'}"),
        LocalObjectStorage(tmp_path / "objects"),
    )
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/scans/images?user_id=local-demo-user",
            files={"image": ("meal.jpg", b"fixture-image", "image/jpeg")},
        )
        assert response.status_code == 201
        job = response.json()
        assert job["status"] == "awaiting_confirmation"
        assert job["portion_g"] is None
        assert job["requires_confirmation"] is True
        assert job["model_version"] == "fixture-no-model-v1"

        stored = client.get(f"/api/v1/scans/{job['id']}")
        assert stored.status_code == 200
        assert stored.json() == job
        assert len(list((tmp_path / "objects" / "images").iterdir())) == 1
