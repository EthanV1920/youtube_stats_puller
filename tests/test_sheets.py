from datetime import datetime, timezone

from app.db.models import StreamSession
from app.services.sheets import GoogleSheetsService


class FakeSheetsService(GoogleSheetsService):
    def __init__(self, rows):
        self.rows = rows
        self.updated = []
        self.appended = []

    @property
    def enabled(self) -> bool:
        return True

    def _get_values(self, spreadsheet_id, range_name):
        return self.rows

    def _update_values(self, spreadsheet_id, range_name, values):
        self.updated.append((spreadsheet_id, range_name, values))

    def _append_values(self, spreadsheet_id, range_name, values):
        self.appended.append((spreadsheet_id, range_name, values))


def test_update_session_updates_existing_sheet_row() -> None:
    service = FakeSheetsService(rows=[["session_id"], ["42"]])
    session = StreamSession(
        id=42,
        video_id="abc123xyz",
        google_sheet_id="sheet123456789",
        video_title="Test Video",
        channel_title="Test Channel",
        started_at=datetime(2026, 6, 22, tzinfo=timezone.utc),
        ended_at=datetime(2026, 6, 22, 1, tzinfo=timezone.utc),
        status="ended",
    )

    service.update_session(session)

    assert service.appended == []
    assert service.updated[0][0] == "sheet123456789"
    assert service.updated[0][1] == "sessions!A2:H2"
    assert service.updated[0][2][0][0] == 42
    assert service.updated[0][2][0][2] == "2026-06-22T01:00:00+00:00"
    assert service.updated[0][2][0][3] == "ended"


def test_update_session_appends_when_sheet_row_is_missing() -> None:
    service = FakeSheetsService(rows=[["session_id"]])
    session = StreamSession(
        id=43,
        video_id="abc123xyz",
        google_sheet_id="sheet123456789",
        started_at=datetime(2026, 6, 22, tzinfo=timezone.utc),
        ended_at=datetime(2026, 6, 22, 1, tzinfo=timezone.utc),
        status="ended",
    )

    service.update_session(session)

    assert service.updated == []
    assert service.appended[0][0] == "sheet123456789"
    assert service.appended[0][1] == "sessions!A:H"
    assert service.appended[0][2][0][0] == 43
