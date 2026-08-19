from pathlib import Path

from fastapi.testclient import TestClient
from foodtaste_api.database import build_session_factory
from foodtaste_api.main import create_app


def register(client: TestClient, email: str) -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "correct-horse-battery-staple"},
    )
    assert response.status_code == 201
    return response.json()


def test_accounts_authenticate_and_cannot_cross_user_boundaries(tmp_path: Path) -> None:
    app = create_app(build_session_factory(f"sqlite:///{tmp_path / 'auth.db'}"))
    with TestClient(app) as client:
        first = register(client, "FIRST@example.com")
        second = register(client, "second@example.com")
        first_headers = {"Authorization": f"Bearer {first['access_token']}"}
        second_headers = {"Authorization": f"Bearer {second['access_token']}"}

        assert client.get(f"/api/v1/profiles/{first['user_id']}").status_code == 401
        saved = client.put(
            f"/api/v1/profiles/{first['user_id']}",
            headers=first_headers,
            json={"consent_version": "dev-1"},
        )
        assert saved.status_code == 200
        assert client.get(
            f"/api/v1/profiles/{first['user_id']}", headers=second_headers
        ).status_code == 403
        assert client.get(
            f"/api/v1/profiles/{first['user_id']}", headers=first_headers
        ).status_code == 200

        login = client.post(
            "/api/v1/auth/login",
            json={"email": "first@example.com", "password": "correct-horse-battery-staple"},
        )
        assert login.status_code == 200
        assert login.json()["user_id"] == first["user_id"]
        assert client.post(
            "/api/v1/auth/login",
            json={"email": "first@example.com", "password": "wrong-password-value"},
        ).status_code == 401