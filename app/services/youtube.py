from __future__ import annotations

import json
from dataclasses import dataclass

import httpx

from app.config import settings


class YouTubeApiError(RuntimeError):
    pass


@dataclass
class VideoSnapshot:
    video_id: str
    video_title: str | None
    channel_title: str | None
    concurrent_viewers: int | None
    view_count: int | None
    like_count: int | None
    comment_count: int | None
    raw_json: str


class YouTubeService:
    base_url = "https://www.googleapis.com/youtube/v3/videos"

    async def fetch_video_snapshot(self, video_id: str) -> VideoSnapshot:
        if not settings.youtube_api_key:
            raise YouTubeApiError("YOUTUBE_API_KEY is not configured.")

        params = {
            "id": video_id,
            "part": "snippet,statistics,liveStreamingDetails",
            "key": settings.youtube_api_key,
        }
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(self.base_url, params=params)
            try:
                response.raise_for_status()
            except httpx.HTTPStatusError as exc:
                raise YouTubeApiError(f"YouTube API request failed: {exc}") from exc

        payload = response.json()
        items = payload.get("items", [])
        if not items:
            raise YouTubeApiError(f"No video found for video_id={video_id}")

        item = items[0]
        snippet = item.get("snippet", {})
        statistics = item.get("statistics", {})
        live_details = item.get("liveStreamingDetails", {})

        return VideoSnapshot(
            video_id=item["id"],
            video_title=snippet.get("title"),
            channel_title=snippet.get("channelTitle"),
            concurrent_viewers=_coerce_int(live_details.get("concurrentViewers")),
            view_count=_coerce_int(statistics.get("viewCount")),
            like_count=_coerce_int(statistics.get("likeCount")),
            comment_count=_coerce_int(statistics.get("commentCount")),
            raw_json=json.dumps(item, separators=(",", ":")),
        )


def _coerce_int(value: str | int | None) -> int | None:
    if value is None:
        return None
    return int(value)
