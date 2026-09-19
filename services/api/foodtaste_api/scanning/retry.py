"""Retry transient recognition failures.

Measured from the demo server, five consecutive calls to the same model with the
same key returned: 20.3s ok, 0.58s ok, HTTP 503 "This model is currently
experiencing high demand", 0.40s ok, and one that never answered inside 30s.
The same calls from a developer laptop succeeded five times out of five in
3-5s. The provider is not down; it is shedding load unevenly, and the error it
returns says so.

A single attempt turns that into a hard 502 for the user. Since a healthy call
answers in well under a second to a few seconds, a short per-attempt deadline
with a couple of retries is strictly better than one long wait: the stalls are
cut early and retried instead of consuming the whole budget.

The total budget matters. The mobile client allows 30s for upload plus
recognition, so attempts x deadline + backoff has to fit inside what is left
after the image arrives. `attempts_fit_budget` states that relationship so the
defaults cannot drift out of range unnoticed.
"""

import logging
import random
import time
from collections.abc import Callable

import httpx

from foodtaste_api.scanning.vision import FoodRecognitionProvider, VisionFoodResult

logger = logging.getLogger(__name__)

# Statuses worth trying again. 503 is the one actually observed; 429, 500, 502
# and 504 are the same class of "ask again shortly" answer.
RETRYABLE_STATUS_CODES = frozenset({429, 500, 502, 503, 504})


def is_transient(error: Exception) -> bool:
    if isinstance(error, httpx.TimeoutException | httpx.ConnectError | httpx.ReadError):
        return True
    if isinstance(error, httpx.HTTPStatusError):
        return error.response.status_code in RETRYABLE_STATUS_CODES
    return False


def attempts_fit_budget(
    attempts: int, deadline_seconds: float, backoff_seconds: float, budget_seconds: float
) -> bool:
    """Whether the worst case fits the time the caller is prepared to wait."""
    waits = sum(backoff_seconds * (2**index) for index in range(max(attempts - 1, 0)))
    return bool(attempts * deadline_seconds + waits <= budget_seconds)


class RetryingRecognitionProvider:
    """Wraps a recognition provider, retrying only transient upstream failures.

    A bad key, an unknown model or a malformed response is not retried: those
    fail the same way every time and retrying only spends the user's patience.
    """

    def __init__(
        self,
        inner: FoodRecognitionProvider,
        max_attempts: int = 3,
        backoff_seconds: float = 0.8,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.inner = inner
        self.name = inner.name
        self.max_attempts = max(1, max_attempts)
        self.backoff_seconds = backoff_seconds
        self.sleep = sleep

    def recognize(self, image_content: bytes) -> VisionFoodResult:
        last_error: Exception | None = None
        for attempt in range(1, self.max_attempts + 1):
            try:
                return self.inner.recognize(image_content)
            except Exception as error:
                if not is_transient(error) or attempt == self.max_attempts:
                    raise
                last_error = error
                # Jitter so concurrent scans do not retry in lockstep and
                # re-create the demand spike being backed off from.
                delay = self.backoff_seconds * (2 ** (attempt - 1))
                delay += random.uniform(0, self.backoff_seconds / 2)
                logger.warning(
                    "Recognition attempt failed, retrying",
                    extra={
                        "provider": self.inner.name,
                        "attempt": attempt,
                        "of": self.max_attempts,
                        "delay_seconds": round(delay, 2),
                        "error": type(error).__name__,
                    },
                )
                self.sleep(delay)
        raise last_error if last_error else RuntimeError("Recognition failed without an error")
