from datetime import date, datetime, timezone
from pathlib import Path

from fastapi.testclient import TestClient
from foodtaste_api.database import build_session_factory
from foodtaste_api.main import create_app
from foodtaste_api.models import ProductBatch, TraceEvent


def test_food_trace_returns_batches_and_chronological_events(tmp_path: Path) -> None:
    session_factory = build_session_factory(f"sqlite:///{tmp_path / 'trace.db'}")
    app = create_app(session_factory)
    with TestClient(app) as client:
        food = client.post(
            "/api/v1/foods/resolve",
            json={
                "scheme": "ean_13",
                "value": "5012345678900",
                "raw_value": "5012345678900",
            },
        ).json()
        with session_factory() as session:
            batch = ProductBatch(
                food_id=food["id"],
                lot_code="LOT-2026-01",
                best_before=date(2027, 1, 1),
                source="epcis-fixture",
            )
            session.add(batch)
            session.flush()
            session.add_all(
                [
                    TraceEvent(
                        batch_id=batch.id,
                        event_type="shipping",
                        event_time=datetime(2026, 8, 12, tzinfo=timezone.utc),
                        location="Warehouse",
                        source="epcis-fixture",
                        payload={},
                    ),
                    TraceEvent(
                        batch_id=batch.id,
                        event_type="commissioning",
                        event_time=datetime(2026, 8, 10, tzinfo=timezone.utc),
                        location="Factory",
                        source="epcis-fixture",
                        payload={},
                    ),
                ]
            )
            session.commit()

        response = client.get(f"/api/v1/foods/{food['id']}/trace")
        assert response.status_code == 200
        trace = response.json()[0]
        assert trace["lot_code"] == "LOT-2026-01"
        assert [event["event_type"] for event in trace["events"]] == [
            "commissioning",
            "shipping",
        ]