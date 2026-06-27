import asyncio
import logging
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.db.database import get_db
from app.db.models import Capture, CaptureStatus, SessionStatus, Sample, StreamSession
from app.schemas.capture import CaptureAcceptedResponse, CaptureCreateRequest, CaptureResponse, CaptureSummary
from app.services.capture import CaptureService

router = APIRouter(prefix="/captures", tags=["captures"])
compat_router = APIRouter(tags=["captures"])
capture_service = CaptureService()
logger = logging.getLogger(__name__)


@router.post("", response_model=CaptureAcceptedResponse, status_code=202)
async def create_capture(
    payload: CaptureCreateRequest, db: Session = Depends(get_db)
) -> CaptureAcceptedResponse:
    return await _create_capture(payload, db)


@router.get("/quick", response_model=CaptureAcceptedResponse, status_code=202)
async def create_capture_quick(
    advertiser_id: Annotated[str, Query(min_length=1, max_length=64)],
    event_id: Annotated[str | None, Query(min_length=1, max_length=128)] = None,
    ad_label: Annotated[str | None, Query(max_length=255)] = None,
    note: str | None = None,
    db: Session = Depends(get_db),
) -> CaptureAcceptedResponse:
    payload = CaptureCreateRequest(
        advertiser_id=advertiser_id,
        event_id=event_id,
        ad_label=ad_label,
        note=note,
    )
    return await _create_capture(payload, db)


@router.get("/once", response_model=CaptureAcceptedResponse, status_code=202)
async def create_single_reading(
    advertiser_id: Annotated[str, Query(min_length=1, max_length=64)],
    event_id: Annotated[str | None, Query(min_length=1, max_length=128)] = None,
    ad_label: Annotated[str | None, Query(max_length=255)] = None,
    note: str | None = None,
    db: Session = Depends(get_db),
) -> CaptureAcceptedResponse:
    payload = CaptureCreateRequest(
        advertiser_id=advertiser_id,
        event_id=event_id,
        ad_label=ad_label,
        note=note,
    )
    return await _create_capture(payload, db, window_seconds=0)


async def _create_capture(
    payload: CaptureCreateRequest, db: Session, window_seconds: int | None = None
) -> CaptureAcceptedResponse:
    session = db.scalar(select(StreamSession).where(StreamSession.status == SessionStatus.ACTIVE.value))
    if session is None:
        logger.warning("capture rejected no active session advertiser_id=%s event_id=%s", payload.advertiser_id, payload.event_id)
        raise HTTPException(status_code=409, detail="No active stream session.")

    capture_service.ensure_advertiser(payload.advertiser_id)
    capture = Capture(
        session_id=session.id,
        advertiser_id=payload.advertiser_id,
        event_id=payload.event_id or f"capture-{uuid4().hex}",
        ad_label=payload.ad_label,
        note=payload.note,
        window_seconds=settings.capture_window_seconds if window_seconds is None else window_seconds,
        poll_interval_seconds=settings.poll_interval_seconds,
        status=CaptureStatus.PENDING.value,
    )
    db.add(capture)
    db.commit()
    db.refresh(capture)
    logger.info(
        "created capture capture_id=%s session_id=%s advertiser_id=%s event_id=%s",
        capture.id,
        capture.session_id,
        capture.advertiser_id,
        capture.event_id,
    )

    asyncio.create_task(capture_service.run_capture(capture.id))

    return CaptureAcceptedResponse(
        id=capture.id,
        event_id=capture.event_id,
        status=capture.status,
    )


@compat_router.post("/capture", response_model=CaptureAcceptedResponse, status_code=202)
async def create_capture_compat(
    payload: CaptureCreateRequest, db: Session = Depends(get_db)
) -> CaptureAcceptedResponse:
    return await create_capture(payload, db)


@compat_router.get("/capture/quick", response_model=CaptureAcceptedResponse, status_code=202)
async def create_capture_quick_compat(
    advertiser_id: Annotated[str, Query(min_length=1, max_length=64)],
    event_id: Annotated[str | None, Query(min_length=1, max_length=128)] = None,
    ad_label: Annotated[str | None, Query(max_length=255)] = None,
    note: str | None = None,
    db: Session = Depends(get_db),
) -> CaptureAcceptedResponse:
    return await create_capture_quick(advertiser_id, event_id, ad_label, note, db)


@compat_router.get("/capture/once", response_model=CaptureAcceptedResponse, status_code=202)
async def create_single_reading_compat(
    advertiser_id: Annotated[str, Query(min_length=1, max_length=64)],
    event_id: Annotated[str | None, Query(min_length=1, max_length=128)] = None,
    ad_label: Annotated[str | None, Query(max_length=255)] = None,
    note: str | None = None,
    db: Session = Depends(get_db),
) -> CaptureAcceptedResponse:
    return await create_single_reading(advertiser_id, event_id, ad_label, note, db)


@router.get("/{capture_id}", response_model=CaptureResponse)
def get_capture(capture_id: int, db: Session = Depends(get_db)) -> CaptureResponse:
    capture = db.get(Capture, capture_id)
    if capture is None:
        raise HTTPException(status_code=404, detail="Capture not found.")

    sample_count = db.scalar(select(func.count()).select_from(Sample).where(Sample.capture_id == capture.id)) or 0
    return CaptureResponse(
        id=capture.id,
        session_id=capture.session_id,
        advertiser_id=capture.advertiser_id,
        event_id=capture.event_id,
        ad_label=capture.ad_label,
        note=capture.note,
        fired_at=capture.fired_at,
        window_seconds=capture.window_seconds,
        poll_interval_seconds=capture.poll_interval_seconds,
        status=capture.status,
        error_message=capture.error_message,
        exported_at=capture.exported_at,
        summary=CaptureSummary(
            viewers_start=capture.viewers_start,
            viewers_peak=capture.viewers_peak,
            viewers_avg=capture.viewers_avg,
            viewers_end=capture.viewers_end,
            viewers_delta=capture.viewers_delta,
            views_gained=capture.views_gained,
            likes_gained=capture.likes_gained,
            comments_gained=capture.comments_gained,
        ),
        sample_count=sample_count,
    )
