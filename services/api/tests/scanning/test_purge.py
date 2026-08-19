from datetime import datetime, timedelta, timezone
from pathlib import Path

from foodtaste_api.database import Base, build_session_factory
from foodtaste_api.models import ScanJob
from foodtaste_api.scanning.purge import purge_expired_images
from foodtaste_api.scanning.storage import LocalObjectStorage


def test_purge_removes_only_expired_terminal_images_and_retains_jobs(tmp_path: Path) -> None:
    session_factory = build_session_factory(f"sqlite:///{tmp_path / 'purge.db'}")
    Base.metadata.create_all(session_factory.kw["bind"])
    storage = LocalObjectStorage(tmp_path / "objects")
    now = datetime(2026, 8, 13, tzinfo=timezone.utc)

    with session_factory() as session:
        jobs = [
            ScanJob(
                user_id="user",
                scan_type="image",
                status=status,
                object_key=f"images/{status}.jpg",
                provider="fixture",
                model_version="v1",
                result={},
                created_at=created_at,
            )
            for status, created_at in (
                ("confirmed", now - timedelta(hours=25)),
                ("cancelled", now - timedelta(hours=23)),
                ("awaiting_confirmation", now - timedelta(hours=48)),
            )
        ]
        session.add_all(jobs)
        session.commit()
        for job in jobs:
            storage.put(job.object_key, b"image")

        assert purge_expired_images(session, storage, retention_hours=24, now=now) == 1
        session.expire_all()
        assert session.get(ScanJob, jobs[0].id).image_deleted_at is not None
        assert session.get(ScanJob, jobs[1].id).image_deleted_at is None
        assert session.get(ScanJob, jobs[2].id).image_deleted_at is None
        assert not (tmp_path / "objects" / jobs[0].object_key).exists()
        assert (tmp_path / "objects" / jobs[1].object_key).exists()
        assert (tmp_path / "objects" / jobs[2].object_key).exists()
        assert purge_expired_images(session, storage, retention_hours=24, now=now) == 0