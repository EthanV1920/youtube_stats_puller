from datetime import datetime

from pydantic import BaseModel, Field


class CaptureCreateRequest(BaseModel):
    advertiser_id: str = Field(min_length=1, max_length=64)
    event_id: str | None = Field(default=None, min_length=1, max_length=128)
    ad_label: str | None = Field(default=None, max_length=255)
    note: str | None = None


class CaptureSummary(BaseModel):
    viewers_start: int | None
    viewers_peak: int | None
    viewers_avg: float | None
    viewers_end: int | None
    viewers_delta: int | None
    views_gained: int | None
    likes_gained: int | None
    comments_gained: int | None


class CaptureResponse(BaseModel):
    id: int
    session_id: int
    advertiser_id: str
    event_id: str
    ad_label: str | None
    note: str | None
    fired_at: datetime
    window_seconds: int
    poll_interval_seconds: int
    status: str
    error_message: str | None
    exported_at: datetime | None
    summary: CaptureSummary
    sample_count: int = 0


class CaptureAcceptedResponse(BaseModel):
    id: int
    event_id: str
    status: str
