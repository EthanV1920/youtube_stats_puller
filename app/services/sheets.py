from __future__ import annotations

from datetime import datetime, timezone
from functools import cached_property
from typing import Any

from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build

from app.config import settings
from app.db.models import Capture, Sample, StreamSession


SHEETS_SCOPE = "https://www.googleapis.com/auth/spreadsheets"

SESSIONS_HEADERS = [
    "session_id",
    "started_at",
    "ended_at",
    "status",
    "video_id",
    "video_title",
    "channel_title",
    "google_sheet_id",
]
SAMPLES_HEADERS = [
    "sample_id",
    "session_id",
    "capture_id",
    "event_id",
    "advertiser_id",
    "ad_label",
    "sampled_at",
    "offset_seconds",
    "concurrent_viewers",
    "view_count",
    "like_count",
    "comment_count",
]
CAPTURES_HEADERS = [
    "capture_id",
    "session_id",
    "event_id",
    "advertiser_id",
    "ad_label",
    "note",
    "fired_at",
    "status",
    "viewers_start",
    "viewers_peak",
    "viewers_avg",
    "viewers_end",
    "viewers_delta",
    "views_gained",
    "likes_gained",
    "comments_gained",
]
CURRENT_HEADERS = [
    "active_session_id",
    "latest_capture_id",
    "latest_status",
    "latest_sample_at",
    "latest_concurrent_viewers",
]


class GoogleSheetsService:
    @property
    def enabled(self) -> bool:
        return bool(settings.google_sheets_enabled and settings.google_application_credentials)

    @cached_property
    def client(self) -> Any:
        credentials = Credentials.from_service_account_file(
            settings.google_application_credentials,
            scopes=[SHEETS_SCOPE],
        )
        return build("sheets", "v4", credentials=credentials, cache_discovery=False)

    def ensure_session_workbook(self, session: StreamSession) -> None:
        if not self._should_write(session):
            return

        existing_titles = self._sheet_titles(session.google_sheet_id)
        requests = []
        for title in ("sessions", "samples", "captures", "current"):
            if title not in existing_titles:
                requests.append({"addSheet": {"properties": {"title": title}}})

        if requests:
            self.client.spreadsheets().batchUpdate(
                spreadsheetId=session.google_sheet_id,
                body={"requests": requests},
            ).execute()

        self._update_values(session.google_sheet_id, "sessions!A1:H1", [SESSIONS_HEADERS])
        self._update_values(session.google_sheet_id, "samples!A1:L1", [SAMPLES_HEADERS])
        self._update_values(session.google_sheet_id, "captures!A1:P1", [CAPTURES_HEADERS])
        self._update_values(session.google_sheet_id, "current!A1:E1", [CURRENT_HEADERS])

    def append_session(self, session: StreamSession) -> None:
        if not self._should_write(session):
            return

        self._append_values(
            session.google_sheet_id,
            "sessions!A:H",
            [
                [
                    session.id,
                    _format_dt(session.started_at),
                    _format_dt(session.ended_at),
                    session.status,
                    session.video_id,
                    session.video_title,
                    session.channel_title,
                    session.google_sheet_id,
                ]
            ],
        )

    def update_session(self, session: StreamSession) -> None:
        if not self._should_write(session):
            return

        row_number = self._find_row_number(session.google_sheet_id, "sessions!A:A", str(session.id))
        values = [
            [
                session.id,
                _format_dt(session.started_at),
                _format_dt(session.ended_at),
                session.status,
                session.video_id,
                session.video_title,
                session.channel_title,
                session.google_sheet_id,
            ]
        ]
        if row_number is None:
            self._append_values(session.google_sheet_id, "sessions!A:H", values)
            return

        self._update_values(session.google_sheet_id, f"sessions!A{row_number}:H{row_number}", values)

    def append_sample(self, session: StreamSession, capture: Capture, sample: Sample) -> None:
        if not self._should_write(session):
            return

        self._append_values(
            session.google_sheet_id,
            "samples!A:L",
            [
                [
                    sample.id,
                    session.id,
                    capture.id,
                    capture.event_id,
                    capture.advertiser_id,
                    capture.ad_label,
                    _format_dt(sample.sampled_at),
                    sample.offset_seconds,
                    sample.concurrent_viewers,
                    sample.view_count,
                    sample.like_count,
                    sample.comment_count,
                ]
            ],
        )
        self.update_current(session, capture, sample)

    def append_capture(self, session: StreamSession, capture: Capture) -> None:
        if not self._should_write(session):
            return

        self._append_values(
            session.google_sheet_id,
            "captures!A:P",
            [
                [
                    capture.id,
                    session.id,
                    capture.event_id,
                    capture.advertiser_id,
                    capture.ad_label,
                    capture.note,
                    _format_dt(capture.fired_at),
                    capture.status,
                    capture.viewers_start,
                    capture.viewers_peak,
                    capture.viewers_avg,
                    capture.viewers_end,
                    capture.viewers_delta,
                    capture.views_gained,
                    capture.likes_gained,
                    capture.comments_gained,
                ]
            ],
        )

    def update_current(self, session: StreamSession, capture: Capture, sample: Sample | None = None) -> None:
        if not self._should_write(session):
            return

        self._update_values(
            session.google_sheet_id,
            "current!A2:E2",
            [
                [
                    session.id,
                    capture.id,
                    capture.status,
                    _format_dt(sample.sampled_at) if sample else "",
                    sample.concurrent_viewers if sample else "",
                ]
            ],
        )

    def _sheet_titles(self, spreadsheet_id: str) -> set[str]:
        response = self.client.spreadsheets().get(
            spreadsheetId=spreadsheet_id,
            fields="sheets.properties.title",
        ).execute()
        return {sheet["properties"]["title"] for sheet in response.get("sheets", [])}

    def _append_values(self, spreadsheet_id: str, range_name: str, values: list[list[Any]]) -> None:
        self.client.spreadsheets().values().append(
            spreadsheetId=spreadsheet_id,
            range=range_name,
            valueInputOption="USER_ENTERED",
            insertDataOption="INSERT_ROWS",
            body={"values": values},
        ).execute()

    def _update_values(self, spreadsheet_id: str, range_name: str, values: list[list[Any]]) -> None:
        self.client.spreadsheets().values().update(
            spreadsheetId=spreadsheet_id,
            range=range_name,
            valueInputOption="USER_ENTERED",
            body={"values": values},
        ).execute()

    def _get_values(self, spreadsheet_id: str, range_name: str) -> list[list[Any]]:
        response = self.client.spreadsheets().values().get(
            spreadsheetId=spreadsheet_id,
            range=range_name,
        ).execute()
        return response.get("values", [])

    def _find_row_number(self, spreadsheet_id: str, range_name: str, needle: str) -> int | None:
        rows = self._get_values(spreadsheet_id, range_name)
        for index, row in enumerate(rows, start=1):
            if row and str(row[0]) == needle:
                return index
        return None

    def _should_write(self, session: StreamSession) -> bool:
        return bool(self.enabled and session.google_sheet_id)


def _format_dt(value: datetime | None) -> str:
    if value is None:
        return ""
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.isoformat()
