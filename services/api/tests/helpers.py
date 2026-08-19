from fastapi.testclient import TestClient


def authenticated_account(
    client: TestClient, email: str = "test-user@example.com"
) -> tuple[str, dict[str, str]]:
    response = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "correct-horse-battery-staple"},
    )
    assert response.status_code == 201
    payload = response.json()
    return payload["user_id"], {"Authorization": f"Bearer {payload['access_token']}"}