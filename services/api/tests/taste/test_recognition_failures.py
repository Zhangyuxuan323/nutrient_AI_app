"""The reason a scan failed must survive the failure."""

from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from foodtaste_api.config import Settings, get_settings
from foodtaste_api.database import build_session_factory
from foodtaste_api.main import create_app, recognition_failure_reason
from foodtaste_api.scanning.vision import VisionFoodResult
from tests.helpers import authenticated_account


class ExplodingProvider:
    name = "test_exploding_provider"

    def __init__(self, error: Exception) -> None:
        self.error = error

    def recognize(self, image_content: bytes) -> VisionFoodResult:
        raise self.error


def _response(status_code: int) -> httpx.Response:
    return httpx.Response(status_code, request=httpx.Request("POST", "https://example.invalid"))


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (httpx.ReadTimeout("slow"), "did not respond within the time limit"),
        (
            httpx.HTTPStatusError("429", request=_response(429).request, response=_response(429)),
            "rate limit or quota exhausted",
        ),
        (
            httpx.HTTPStatusError("403", request=_response(403).request, response=_response(403)),
            "rejected the credentials",
        ),
        (
            httpx.HTTPStatusError("404", request=_response(404).request, response=_response(404)),
            "no longer served",
        ),
        (httpx.ConnectError("dns"), "could not be reached"),
        (ValueError("bad json"), "ValueError"),
    ],
)
def test_failure_reasons_distinguish_the_causes(error: Exception, expected: str) -> None:
    assert expected in recognition_failure_reason(error)


def test_reason_never_leaks_the_request_that_carries_the_api_key() -> None:
    """The provider passes its key as a query parameter; it must not be echoed."""
    request = httpx.Request("POST", "https://generativelanguage.googleapis.com/v1beta?key=SECRET")
    error = httpx.HTTPStatusError(
        "boom", request=request, response=httpx.Response(429, request=request)
    )
    assert "SECRET" not in recognition_failure_reason(error)
    assert "key=" not in recognition_failure_reason(error)


def test_failed_scan_records_and_returns_the_reason(tmp_path: Path) -> None:
    get_settings.cache_clear()
    app = create_app(
        build_session_factory(f"sqlite:///{tmp_path / 'vision.db'}"),
        recognition_provider=ExplodingProvider(httpx.ReadTimeout("slow")),
    )
    with TestClient(app) as client:
        user_id, headers = authenticated_account(client)
        response = client.post(
            f"/api/v1/scans/images?user_id={user_id}",
            headers=headers,
            files={"image": ("food.jpg", b"\xff\xd8\xff\xe0 not-a-real-jpeg", "image/jpeg")},
        )
        assert response.status_code == 502
        detail = response.json()["detail"]
        assert "did not respond within the time limit" in detail["reason"]

        # The reason is also persisted, so a tester's failure stays diagnosable
        # after the fact without shell access to the container.
        job = client.get(f"/api/v1/scans/{detail['scan_job_id']}", headers=headers).json()
        assert job["status"] == "failed"
        assert any("time limit" in warning for warning in job["warnings"])


def test_vision_budget_is_separate_from_the_provider_budget() -> None:
    """A budget sized for a barcode JSON fetch is the wrong shape for an image model.

    Asserted on the declared defaults rather than a loaded Settings instance,
    because a developer's own .env would otherwise decide whether this passes -
    which is exactly the difference that hid the original bug: the laptop
    configured a longer budget, the server did not, and only the server failed.

    The vision deadline is deliberately *shorter* than the provider one, not
    longer: it is per attempt, and the model stalls more often than it is
    slow, so cutting early and retrying beats waiting.
    """
    fields = Settings.model_fields
    assert fields["provider_timeout_seconds"].default == 4.0
    assert fields["vision_timeout_seconds"].default < fields["vision_budget_seconds"].default
    assert fields["vision_max_attempts"].default > 1
