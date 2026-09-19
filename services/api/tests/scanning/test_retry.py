"""Retry only what retrying can fix, and only for as long as the caller waits."""

from decimal import Decimal

import httpx
import pytest
from foodtaste_api.scanning.retry import (
    RetryingRecognitionProvider,
    attempts_fit_budget,
    is_transient,
)
from foodtaste_api.scanning.vision import VisionCandidate, VisionFoodResult


class ScriptedProvider:
    """Raises the scripted errors in order, then succeeds."""

    name = "scripted"

    def __init__(self, *errors: Exception) -> None:
        self.errors = list(errors)
        self.calls = 0

    def recognize(self, image_content: bytes) -> VisionFoodResult:
        self.calls += 1
        if self.errors:
            raise self.errors.pop(0)
        return VisionFoodResult(
            food_candidates=(VisionCandidate("Apple", Decimal("0.9")),),
            portion_g=None,
            portion_method="user_required",
            confidence=Decimal("0.9"),
            model_version="scripted-1",
            warnings=(),
        )


def response(status_code: int) -> httpx.HTTPStatusError:
    request = httpx.Request("POST", "https://example.invalid")
    return httpx.HTTPStatusError(
        str(status_code), request=request, response=httpx.Response(status_code, request=request)
    )


def retrying(provider: ScriptedProvider, **kwargs: object) -> RetryingRecognitionProvider:
    slept: list[float] = []
    wrapper = RetryingRecognitionProvider(
        provider, sleep=slept.append, **kwargs  # type: ignore[arg-type]
    )
    wrapper.slept = slept  # type: ignore[attr-defined]
    return wrapper


def test_recovers_from_the_503_the_server_actually_returned() -> None:
    """Observed in production: "This model is currently experiencing high demand"."""
    provider = ScriptedProvider(response(503))
    result = retrying(provider).recognize(b"image")
    assert result.food_candidates[0].label == "Apple"
    assert provider.calls == 2


def test_recovers_from_a_stalled_call() -> None:
    provider = ScriptedProvider(httpx.ReadTimeout("stalled"), response(503))
    assert retrying(provider).recognize(b"image").model_version == "scripted-1"
    assert provider.calls == 3


def test_gives_up_after_the_configured_attempts() -> None:
    provider = ScriptedProvider(response(503), response(503), response(503))
    with pytest.raises(httpx.HTTPStatusError):
        retrying(provider, max_attempts=3).recognize(b"image")
    assert provider.calls == 3


@pytest.mark.parametrize("status_code", [400, 401, 403, 404, 422])
def test_permanent_failures_are_not_retried(status_code: int) -> None:
    """A bad key or a missing model fails identically every time."""
    provider = ScriptedProvider(response(status_code))
    with pytest.raises(httpx.HTTPStatusError):
        retrying(provider).recognize(b"image")
    assert provider.calls == 1


def test_a_programming_error_is_not_retried() -> None:
    provider = ScriptedProvider(ValueError("malformed response"))
    with pytest.raises(ValueError):
        retrying(provider).recognize(b"image")
    assert provider.calls == 1


def test_backoff_grows_between_attempts() -> None:
    provider = ScriptedProvider(response(503), response(503))
    wrapper = retrying(provider, backoff_seconds=1.0)
    wrapper.recognize(b"image")
    slept = wrapper.slept  # type: ignore[attr-defined]
    assert len(slept) == 2
    assert 1.0 <= slept[0] < 1.5  # base plus jitter
    assert slept[1] > slept[0]  # doubled


@pytest.mark.parametrize(
    ("status_code", "expected"),
    [(429, True), (500, True), (502, True), (503, True), (504, True), (401, False), (404, False)],
)
def test_transient_classification(status_code: int, expected: bool) -> None:
    assert is_transient(response(status_code)) is expected


def test_defaults_fit_the_mobile_clients_patience() -> None:
    """The app waits 30s for upload plus recognition; the server must finish first."""
    from foodtaste_api.config import Settings

    fields = Settings.model_fields
    assert attempts_fit_budget(
        fields["vision_max_attempts"].default,
        fields["vision_timeout_seconds"].default,
        fields["vision_retry_backoff_seconds"].default,
        fields["vision_budget_seconds"].default,
    )
    # And a configuration that cannot fit is rejected rather than silently used.
    assert not attempts_fit_budget(3, 20.0, 0.8, 25.0)
