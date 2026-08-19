import asyncio
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from foodtaste_api.models import ScanJob, now_utc
from foodtaste_api.scanning.storage import ObjectStorage

logger = logging.getLogger(__name__)
TERMINAL_SCAN_STATUSES = ("confirmed", "cancelled", "failed")


def purge_expired_images(
    session: Session,
    storage: ObjectStorage,
    *,
    retention_hours: int,
    now: datetime | None = None,
) -> int:
    cutoff = (now or datetime.now(timezone.utc)) - timedelta(hours=retention_hours)
    jobs = session.scalars(
        select(ScanJob).where(
            ScanJob.status.in_(TERMINAL_SCAN_STATUSES),
            ScanJob.image_deleted_at.is_(None),
            ScanJob.created_at <= cutoff,
        )
    ).all()
    for job in jobs:
        storage.delete(job.object_key)
        job.image_deleted_at = now_utc()
        logger.info("Purged retained scan image", extra={"scan_id": job.id})
    session.commit()
    return len(jobs)


async def run_image_purge_loop(
    session_factory: sessionmaker[Session],
    storage: ObjectStorage,
    *,
    retention_hours: int,
    interval_seconds: int,
) -> None:
    while True:
        try:
            with session_factory() as session:
                purge_expired_images(
                    session,
                    storage,
                    retention_hours=retention_hours,
                )
        except Exception:
            logger.exception("Image purge cycle failed")
        await asyncio.sleep(interval_seconds)