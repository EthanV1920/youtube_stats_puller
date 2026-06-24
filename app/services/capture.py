from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from statistics import mean

from sqlalchemy import select

from app.config import settings
from app.db.database import SessionLocal
from app.db.models import Advertiser, Capture, CaptureStatus, Sample, StreamSession
from app.services.sheets import GoogleSheetsService
from app.services.youtube import YouTubeService

logger = logging.getLogger(__name__)


class CaptureService:
    def __init__(self) -> None:
        self.youtube = YouTubeService()
        self.sheets = GoogleSheetsService()

    async def run_capture(self, capture_id: int) -> None:
        db = SessionLocal()
        try:
            capture = db.get(Capture, capture_id)
            if capture is None:
                return

            capture.status = CaptureStatus.RUNNING.value
            db.commit()
            db.refresh(capture)
            logger.info("started capture capture_id=%s", capture.id)

            session = db.get(StreamSession, capture.session_id)
            if session is None:
                raise RuntimeError("Active stream session was not found.")

            offsets = range(0, capture.window_seconds + 1, capture.poll_interval_seconds)
            for offset in offsets:
                snapshot = await self.youtube.fetch_video_snapshot(session.video_id)
                if session.video_title is None:
                    session.video_title = snapshot.video_title
                if session.channel_title is None:
                    session.channel_title = snapshot.channel_title

                sample = Sample(
                    capture_id=capture.id,
                    offset_seconds=offset,
                    concurrent_viewers=snapshot.concurrent_viewers,
                    view_count=snapshot.view_count,
                    like_count=snapshot.like_count,
                    comment_count=snapshot.comment_count,
                    raw_json=snapshot.raw_json,
                )
                db.add(sample)
                db.commit()
                db.refresh(sample)
                logger.info(
                    "stored sample capture_id=%s sample_id=%s offset_seconds=%s concurrent_viewers=%s",
                    capture.id,
                    sample.id,
                    sample.offset_seconds,
                    sample.concurrent_viewers,
                )

                self._try_sheet_write(lambda: self.sheets.append_sample(session, capture, sample))

                if offset != capture.window_seconds:
                    await asyncio.sleep(capture.poll_interval_seconds)

            db.refresh(capture)
            self._apply_summary(db, capture)
            capture.status = CaptureStatus.COMPLETED.value
            capture.error_message = None
            db.commit()
            db.refresh(capture)
            logger.info(
                "completed capture capture_id=%s viewers_start=%s viewers_peak=%s viewers_avg=%s viewers_end=%s",
                capture.id,
                capture.viewers_start,
                capture.viewers_peak,
                capture.viewers_avg,
                capture.viewers_end,
            )
            exported = self._try_sheet_write(lambda: self.sheets.append_capture(session, capture))
            if exported:
                capture.exported_at = datetime.now(timezone.utc)
                db.commit()
                db.refresh(capture)
            latest_sample = db.scalars(
                select(Sample)
                .where(Sample.capture_id == capture.id)
                .order_by(Sample.offset_seconds.desc())
                .limit(1)
            ).first()
            self._try_sheet_write(lambda: self.sheets.update_current(session, capture, latest_sample))
        except Exception as exc:
            db.rollback()
            capture = db.get(Capture, capture_id)
            if capture is not None:
                capture.status = CaptureStatus.FAILED.value
                capture.error_message = str(exc)
                db.commit()
                logger.exception("failed capture capture_id=%s error=%s", capture.id, exc)
        finally:
            db.close()

    def _try_sheet_write(self, action) -> bool:
        try:
            action()
            return True
        except Exception:
            # Sheets is live reporting only. SQLite remains the source of truth.
            logger.exception("failed sheets write")
            return False

    def ensure_advertiser(self, advertiser_id: str) -> None:
        db = SessionLocal()
        try:
            advertiser = db.get(Advertiser, advertiser_id)
            if advertiser is None:
                db.add(Advertiser(id=advertiser_id, name=advertiser_id))
                db.commit()
        finally:
            db.close()

    def _apply_summary(self, db, capture: Capture) -> None:
        samples = db.scalars(
            select(Sample).where(Sample.capture_id == capture.id).order_by(Sample.offset_seconds.asc())
        ).all()
        if not samples:
            return

        viewer_points = [sample.concurrent_viewers for sample in samples if sample.concurrent_viewers is not None]
        if viewer_points:
            capture.viewers_start = samples[0].concurrent_viewers
            capture.viewers_peak = max(viewer_points)
            capture.viewers_avg = round(mean(viewer_points), 2)
            capture.viewers_end = samples[-1].concurrent_viewers
            if capture.viewers_start is not None and capture.viewers_end is not None:
                capture.viewers_delta = capture.viewers_end - capture.viewers_start

        capture.views_gained = _delta(samples[0].view_count, samples[-1].view_count)
        capture.likes_gained = _delta(samples[0].like_count, samples[-1].like_count)
        capture.comments_gained = _delta(samples[0].comment_count, samples[-1].comment_count)


def _delta(start: int | None, end: int | None) -> int | None:
    if start is None or end is None:
        return None
    return end - start
