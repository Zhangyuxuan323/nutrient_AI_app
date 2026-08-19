"""Isolate tests from the developer's real .env.

`Settings` (see foodtaste_api/config.py) loads `env_file=".env"` relative to the
process cwd, so whatever `FOODTASTE_VISION_PROVIDER` / `FOODTASTE_HUGGINGFACE_TOKEN`
a developer has configured for manual device testing otherwise leaks into the
automated test suite, making it network-dependent and non-deterministic.
"""

import pytest
from foodtaste_api.config import get_settings


@pytest.fixture(autouse=True)
def _isolated_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FOODTASTE_VISION_PROVIDER", "fixture")
    monkeypatch.delenv("FOODTASTE_HUGGINGFACE_TOKEN", raising=False)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
