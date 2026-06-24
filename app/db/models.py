from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class SessionStatus(StrEnum):
    ACTIVE = "active"
    ENDED = "ended"


class CaptureStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class StreamSession(Base):
    __tablename__ = "stream_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    video_id: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    channel_id: Mapped[str | None] = mapped_column(String(64))
    google_sheet_id: Mapped[str | None] = mapped_column(String(128))
    video_title: Mapped[str | None] = mapped_column(String(255))
    channel_title: Mapped[str | None] = mapped_column(String(255))
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(32), default=SessionStatus.ACTIVE.value)

    captures: Mapped[list["Capture"]] = relationship(back_populates="session")


class Advertiser(Base):
    __tablename__ = "advertisers"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str | None] = mapped_column(String(255))
    contact: Mapped[str | None] = mapped_column(String(255))
    notes: Mapped[str | None] = mapped_column(Text)

    captures: Mapped[list["Capture"]] = relationship(back_populates="advertiser")


class Capture(Base):
    __tablename__ = "captures"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("stream_sessions.id"), index=True)
    advertiser_id: Mapped[str] = mapped_column(ForeignKey("advertisers.id"), index=True)
    event_id: Mapped[str] = mapped_column(String(128), index=True)
    ad_label: Mapped[str | None] = mapped_column(String(255))
    note: Mapped[str | None] = mapped_column(Text)
    fired_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    window_seconds: Mapped[int] = mapped_column(Integer, nullable=False)
    poll_interval_seconds: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default=CaptureStatus.PENDING.value)
    error_message: Mapped[str | None] = mapped_column(Text)
    viewers_start: Mapped[int | None] = mapped_column(Integer)
    viewers_peak: Mapped[int | None] = mapped_column(Integer)
    viewers_avg: Mapped[float | None] = mapped_column(Float)
    viewers_end: Mapped[int | None] = mapped_column(Integer)
    viewers_delta: Mapped[int | None] = mapped_column(Integer)
    views_gained: Mapped[int | None] = mapped_column(Integer)
    likes_gained: Mapped[int | None] = mapped_column(Integer)
    comments_gained: Mapped[int | None] = mapped_column(Integer)
    exported_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    session: Mapped[StreamSession] = relationship(back_populates="captures")
    advertiser: Mapped[Advertiser] = relationship(back_populates="captures")
    samples: Mapped[list["Sample"]] = relationship(back_populates="capture")


class Sample(Base):
    __tablename__ = "samples"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    capture_id: Mapped[int] = mapped_column(ForeignKey("captures.id"), index=True)
    sampled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    offset_seconds: Mapped[int] = mapped_column(Integer, nullable=False)
    concurrent_viewers: Mapped[int | None] = mapped_column(Integer)
    view_count: Mapped[int | None] = mapped_column(Integer)
    like_count: Mapped[int | None] = mapped_column(Integer)
    comment_count: Mapped[int | None] = mapped_column(Integer)
    raw_json: Mapped[str] = mapped_column(Text, nullable=False)

    capture: Mapped[Capture] = relationship(back_populates="samples")
