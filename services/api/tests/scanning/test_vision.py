from foodtaste_api.scanning.vision import FixtureFoodRecognitionProvider


def test_fixture_recognition_cannot_bypass_confirmation() -> None:
    result = FixtureFoodRecognitionProvider().recognize("images/test.jpg")

    assert result.requires_confirmation is True
    assert result.portion_g is None
    assert result.portion_method == "user_required"
    assert result.model_version == "fixture-candidates-v2"
