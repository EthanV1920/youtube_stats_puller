from datetime import datetime

from pydantic import BaseModel, Field


class SessionStartRequest(BaseModel):
    video_id: str | None = Field(default=None, min_length=3)
    channel_id: str | None = Field(default=None, min_length=3)
    google_sheet_id: str | None = Field(default=None, min_length=10, max_length=128)


class SessionResponse(BaseModel):
    id: int
    video_id: str
    channel_id: str | None
    google_sheet_id: str | None
    video_title: str | None
    channel_title: str | None
    started_at: datetime
    ended_at: datetime | None
    status: str

    model_config = {"from_attributes": True}
