import json
from decimal import Decimal

import httpx
import pytest
from foodtaste_api.scanning.vision import (
    SUPPORTED_PRODUCE_LABELS,
    FixtureFoodRecognitionProvider,
    GeminiFoodRecognitionProvider,
    HuggingFaceFoodRecognitionProvider,
)


def test_fixture_recognition_cannot_bypass_confirmation() -> None:
    result = FixtureFoodRecognitionProvider().recognize(b"fixture-image")

    assert result.requires_confirmation is True
    assert result.portion_g is None
    assert result.portion_method == "user_required"
    assert result.model_version == "fixture-candidates-v2"


def test_huggingface_recognition_maps_supported_fruit_labels() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.content == b"actual-image"
        return httpx.Response(
            200,
            json=[
                {"label": "Granny Smith", "score": 0.91},
                {"label": "banana", "score": 0.07},
                {"label": "plate", "score": 0.01},
            ],
        )

    provider = HuggingFaceFoodRecognitionProvider(
        "test-token",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    result = provider.recognize(b"actual-image")

    assert [candidate.label for candidate in result.food_candidates] == ["Apple", "Banana"]
    assert result.confidence == Decimal("0.91")
    assert result.requires_confirmation is True


def test_huggingface_recognition_maps_supported_vegetable_labels() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json=[
                {"label": "broccoli", "score": 0.88},
                {"label": "cucumber, cuke", "score": 0.5},
                {"label": "carrot", "score": 0.4},
            ],
        )

    provider = HuggingFaceFoodRecognitionProvider(
        "test-token",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    result = provider.recognize(b"actual-image")

    assert [candidate.label for candidate in result.food_candidates] == ["Broccoli", "Cucumber"]
    assert result.confidence == Decimal("0.88")


def test_huggingface_recognition_warns_when_nothing_supported_is_recognized() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=[{"label": "vase", "score": 0.9}])

    provider = HuggingFaceFoodRecognitionProvider(
        "test-token",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    result = provider.recognize(b"actual-image")

    assert result.food_candidates == ()
    assert "No supported fruit or vegetable was recognized" in result.warnings[0]


def test_kiwi_label_is_correctly_wired_when_the_model_emits_it() -> None:
    # google/vit-base-patch16-224 (ImageNet-1k) has no "kiwi" class, so the model never
    # actually emits this label in production. This proves the mapping itself has no bug:
    # *if* a future model emits "kiwi", it resolves correctly.
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=[{"label": "kiwi", "score": 0.75}])

    provider = HuggingFaceFoodRecognitionProvider(
        "test-token",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    result = provider.recognize(b"actual-image")

    assert [candidate.label for candidate in result.food_candidates] == ["Kiwi"]


def _gemini_response(candidates: list[dict]) -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "candidates": [
                {"content": {"parts": [{"text": json.dumps({"candidates": candidates})}]}}
            ]
        },
    )


def test_gemini_recognition_maps_onion_and_kiwi() -> None:
    # Unlike the ImageNet-based provider, onion and kiwi both have no fixed-class ceiling
    # here: Gemini is open-vocabulary, constrained only by our prompt whitelist.
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.params["key"] == "test-key"
        return _gemini_response(
            [
                {"label": "Onion", "confidence": 0.93},
                {"label": "Kiwi", "confidence": 0.4},
            ]
        )

    provider = GeminiFoodRecognitionProvider(
        "test-key",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    result = provider.recognize(b"actual-image")

    assert [candidate.label for candidate in result.food_candidates] == ["Onion", "Kiwi"]
    assert result.confidence == Decimal("0.93")
    assert result.requires_confirmation is True


def test_gemini_recognition_rejects_names_outside_the_vocabulary() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return _gemini_response([{"label": "Cheeseburger", "confidence": 0.99}])

    provider = GeminiFoodRecognitionProvider(
        "test-key",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    result = provider.recognize(b"actual-image")

    assert result.food_candidates == ()
    assert "No supported fruit or vegetable was recognized" in result.warnings[0]


def test_gemini_recognition_handles_empty_candidates() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return _gemini_response([])

    provider = GeminiFoodRecognitionProvider(
        "test-key",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    result = provider.recognize(b"actual-image")

    assert result.food_candidates == ()
    assert result.confidence == Decimal("0")


def test_gemini_recognition_raises_on_malformed_response() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"candidates": []})

    provider = GeminiFoodRecognitionProvider(
        "test-key",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    with pytest.raises(ValueError):
        provider.recognize(b"actual-image")


def test_onion_has_no_imagenet_class_so_it_cannot_be_recognized() -> None:
    # ImageNet-1k (what google/vit-base-patch16-224 was trained on) has no "onion" class,
    # so no raw label the model can emit will ever contain "onion". This is a model
    # capability limit, not a whitelist oversight, so "onion" is intentionally absent.
    assert "onion" not in SUPPORTED_PRODUCE_LABELS

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=[{"label": "shower cap", "score": 0.3}])

    provider = HuggingFaceFoodRecognitionProvider(
        "test-token",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    result = provider.recognize(b"actual-image")

    assert result.food_candidates == ()
