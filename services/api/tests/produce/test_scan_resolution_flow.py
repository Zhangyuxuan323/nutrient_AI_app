"""End-to-end coverage of the scan endpoint across every identifier kind."""

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from fastapi.testclient import TestClient
from foodtaste_api.database import build_session_factory
from foodtaste_api.main import create_app


@contextmanager
def scan_client(tmp_path: Path) -> Iterator[TestClient]:
    app = create_app(build_session_factory(f"sqlite:///{tmp_path / 'scan.db'}"))
    with TestClient(app) as client:
        yield client


def scan(client: TestClient, scheme: str, value: str):  # type: ignore[no-untyped-def]
    return client.post(
        "/api/v1/scans/identifier",
        json={"scheme": scheme, "value": value, "raw_value": value},
    )


def test_produce_code_resolves_to_a_catalog_food_with_a_serving(tmp_path: Path) -> None:
    with scan_client(tmp_path) as client:
        response = scan(client, "plu", "4011")
        assert response.status_code == 200
        body = response.json()
        assert body["food"]["name"] == "Banana"
        assert body["context"]["identifier_kind"] == "plu"
        assert body["context"]["organic"] is False
        # A loose banana is offered as one banana, not as "enter grams".
        assert body["suggested_portion_g"] == "118"
        assert "banana" in body["suggested_portion_label"]


def test_organic_prefix_is_reported_to_the_user(tmp_path: Path) -> None:
    with scan_client(tmp_path) as client:
        body = scan(client, "plu", "94011").json()
        assert body["context"]["organic"] is True
        assert any("organic" in note for note in body["context"]["notes"])


def test_cultivar_detail_is_disclosed_rather_than_implied(tmp_path: Path) -> None:
    """4017 is Granny Smith; the nutrients are generic Apple. Say so."""
    with scan_client(tmp_path) as client:
        body = scan(client, "plu", "4017").json()
        assert body["food"]["name"] == "Apple"
        assert body["context"]["plu_description"] == "Large Granny Smith Apples"
        assert any("cultivar" in note for note in body["context"]["notes"])


def test_unassigned_produce_code_explains_the_fallback(tmp_path: Path) -> None:
    with scan_client(tmp_path) as client:
        response = scan(client, "plu", "9999")
        assert response.status_code == 404
        detail = response.json()["detail"]
        assert "not an assigned IFPS code" in detail["detail"]
        assert "catalog" in detail["hint"]


def test_in_store_label_is_refused_but_still_returns_what_it_carried(tmp_path: Path) -> None:
    with scan_client(tmp_path) as client:
        response = scan(client, "ean_13", "0212345018500")
        assert response.status_code == 404
        context = response.json()["detail"]["context"]
        assert context["identifier_kind"] == "in_store_variable_weight"
        assert context["in_store_item_code"] == "12345"
        # The weight is offered but explicitly not confirmed.
        assert context["net_weight_g"] == "1850"
        assert context["weight_confirmed"] is False


def test_fixture_barcode_still_resolves(tmp_path: Path) -> None:
    with scan_client(tmp_path) as client:
        response = scan(client, "ean_13", "5012345678900")
        assert response.status_code == 200
        assert response.json()["context"]["identifier_kind"] == "ean_13"


def test_repeated_produce_scan_reuses_the_same_food(tmp_path: Path) -> None:
    with scan_client(tmp_path) as client:
        first = scan(client, "plu", "4062").json()
        second = scan(client, "plu", "4062").json()
        assert first["food"]["id"] == second["food"]["id"]


def test_taste_profile_is_available_for_a_scanned_food(tmp_path: Path) -> None:
    with scan_client(tmp_path) as client:
        food_id = scan(client, "plu", "4011").json()["food"]["id"]

        profile = client.get(f"/api/v1/foods/{food_id}/taste-profile")
        assert profile.status_code == 200
        body = profile.json()
        assert body["food_name"] == "Banana"
        assert len(body["scores"]) == 21

        scores = {score["key"]: score for score in body["scores"]}
        # Composition-derived metrics carry a stated basis.
        assert scores["sweetness"]["assessment"] == "computed"
        assert "sucrose" in scores["sweetness"]["basis"]
        assert scores["moisture"]["assessment"] == "computed"
        # Panel metrics with no seed score stay unknown rather than zero.
        assert scores["tingling"]["score"] is None
        assert scores["tingling"]["assessment"] == "unassessed"


def test_standard_endpoint_publishes_every_metric_and_its_anchors(tmp_path: Path) -> None:
    with scan_client(tmp_path) as client:
        body = client.get("/api/v1/taste/standard").json()
        assert len(body["metrics"]) == 21
        kangaroo = next(m for m in body["metrics"] if m["key"] == "gaminess")
        assert kangaroo["anchor_hundred"] == "Australian kangaroo meat"
        assert kangaroo["name_zh"] == "膻度"


def test_taste_tags_are_derived_from_scores_not_hand_written(tmp_path: Path) -> None:
    """A food's tags must agree with its scores, because they come from them."""
    with scan_client(tmp_path) as client:
        lemon = scan(client, "plu", "4053").json()["food"]
        assert "sour" in lemon["taste_attributes"]

        cucumber = scan(client, "plu", "4062").json()["food"]
        assert "juicy" in cucumber["texture_attributes"]
        assert "crisp" in cucumber["texture_attributes"]


def test_metric_ranking_is_compact_and_ordered(tmp_path: Path) -> None:
    """The full profile set is ~650 KB; one axis must not cost that."""
    with scan_client(tmp_path) as client:
        response = client.get("/api/v1/taste/metrics/sweetness/ranking", params={"limit": 5})
        assert response.status_code == 200
        body = response.json()

        assert body["metric"]["name_zh"] == "甜度"
        assert body["total_scored"] > 100  # sweetness is computed for every food
        assert len(body["entries"]) == 5

        scores = [entry["score"] for entry in body["entries"]]
        assert scores == sorted(scores, reverse=True)
        # A date is the sweetest thing in the catalog by a wide margin.
        assert body["entries"][0]["food_name"] == "Date"
        assert body["entries"][0]["assessment"] == "computed"


def test_metric_ranking_excludes_unscored_foods(tmp_path: Path) -> None:
    with scan_client(tmp_path) as client:
        body = client.get("/api/v1/taste/metrics/gaminess/ranking").json()
        # Gaminess is panel-assessed and only applies to meat, so the ranking is
        # short rather than padded with zeroes for every vegetable.
        assert 0 < body["total_scored"] < 20
        assert body["entries"][0]["food_name"] == "Kangaroo fillet"
        assert body["entries"][0]["score"] == 100.0
        assert all(entry["assessment"] == "seed" for entry in body["entries"])


def test_unknown_metric_is_a_404(tmp_path: Path) -> None:
    with scan_client(tmp_path) as client:
        assert client.get("/api/v1/taste/metrics/umami/ranking").status_code == 404
