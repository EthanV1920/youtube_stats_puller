import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import SessionStatus, StreamSession
from app.schemas.session import SessionResponse, SessionStartRequest
from app.services.sheets import GoogleSheetsService
from app.services.youtube import YouTubeApiError, YouTubeService

router = APIRouter(prefix="/session", tags=["session"])
logger = logging.getLogger(__name__)


@router.post("/start", response_model=SessionResponse)
async def start_session(payload: SessionStartRequest, db: Session = Depends(get_db)) -> StreamSession:
    if not payload.video_id and not payload.channel_id:
        raise HTTPException(status_code=422, detail="Provide video_id or channel_id.")
    if payload.channel_id and not payload.video_id:
        raise HTTPException(status_code=501, detail="channel_id resolution is not implemented yet.")

    existing = db.scalar(
        select(StreamSession).where(StreamSession.status == SessionStatus.ACTIVE.value)
    )
    if existing:
        existing.status = SessionStatus.ENDED.value
        existing.ended_at = datetime.now(timezone.utc)
        db.add(existing)
        logger.info("ended previous active session session_id=%s", existing.id)

    session = StreamSession(
        video_id=payload.video_id,
        channel_id=payload.channel_id,
        google_sheet_id=payload.google_sheet_id,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    logger.info(
        "started session session_id=%s video_id=%s google_sheet_id=%s",
        session.id,
        session.video_id,
        session.google_sheet_id,
    )

    try:
        snapshot = await YouTubeService().fetch_video_snapshot(session.video_id)
        session.video_title = snapshot.video_title
        session.channel_title = snapshot.channel_title
        db.commit()
        db.refresh(session)
    except YouTubeApiError:
        logger.warning("failed to enrich session from YouTube session_id=%s video_id=%s", session.id, session.video_id)
        db.refresh(session)

    sheets = GoogleSheetsService()
    try:
        sheets.ensure_session_workbook(session)
        sheets.append_session(session)
    except Exception:
        logger.exception("failed to write session start to sheets session_id=%s", session.id)
        pass

    return session


@router.get("/current", response_model=SessionResponse)
def get_current_session(db: Session = Depends(get_db)) -> StreamSession:
    session = db.scalar(select(StreamSession).where(StreamSession.status == SessionStatus.ACTIVE.value))
    if session is None:
        raise HTTPException(status_code=404, detail="No active session.")
    return session


@router.post("/end", response_model=SessionResponse)
def end_current_session(db: Session = Depends(get_db)) -> StreamSession:
    session = db.scalar(select(StreamSession).where(StreamSession.status == SessionStatus.ACTIVE.value))
    if session is None:
        raise HTTPException(status_code=404, detail="No active session.")

    session.status = SessionStatus.ENDED.value
    session.ended_at = datetime.now(timezone.utc)
    db.add(session)
    db.commit()
    db.refresh(session)
    logger.info("ended session session_id=%s", session.id)
    try:
        GoogleSheetsService().update_session(session)
    except Exception:
        logger.exception("failed to write session end to sheets session_id=%s", session.id)
        pass
    return session
