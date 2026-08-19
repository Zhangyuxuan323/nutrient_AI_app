from pathlib import Path

from fastapi.testclient import TestClient
from foodtaste_api.database import build_session_factory
from foodtaste_api.main import create_app
from foodtaste_api.scanning.storage import LocalObjectStorage

from tests.helpers import authenticated_account


def test_account_export_and_deletion_cover_user_data_and_images(tmp_path: Path) -> None:
    storage = LocalObjectStorage(tmp_path / "objects")
    app = create_app(build_session_factory(f"sqlite:///{tmp_path / 'privacy.db'}"), storage)
    with TestClient(app) as client:
        user_id, headers = authenticated_account(client, "privacy@example.com")
        assert client.put(
            f"/api/v1/profiles/{user_id}",
            headers=headers,
            json={"allergies": ["peanut"], "consent_version": "dev-1"},
        ).status_code == 200
        scan = client.post(
            f"/api/v1/scans/images?user_id={user_id}",
            headers=headers,
            files={"image": ("meal.jpg", b"private-image", "image/jpeg")},
        ).json()

        exported = client.get("/api/v1/account/export", headers=headers)
        assert exported.status_code == 200
        assert exported.json()["account"]["email"] == "privacy@example.com"
        assert exported.json()["profile"]["allergies"] == ["peanut"]
        assert exported.json()["scans"][0]["id"] == scan["id"]
        assert list((tmp_path / "objects" / "images").iterdir())

        assert client.delete("/api/v1/account", headers=headers).status_code == 204
        assert not list((tmp_path / "objects" / "images").iterdir())
        assert client.get("/api/v1/account/export", headers=headers).status_code == 401