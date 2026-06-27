from fastapi.testclient import TestClient

from app.config import settings
from app.db.database import SessionLocal
from app.db.models import Capture
from app.main import app
from app.routes import captures as capture_routes


async def _noop_capture(_: int) -> None:
    return None


def test_repeated_capture_payload_creates_new_capture_each_time() -> None:
    with TestClient(app) as client:
        session_response = client.post("/session/start", json={"video_id": "repeat123xyz"})
        assert session_response.status_code == 200

        payload = {
            "advertiser_id": "redbull",
            "event_id": "same-button-url",
            "ad_label": "30s mid-roll",
        }
        first_response = client.post("/capture", json=payload)
        second_response = client.post("/capture", json=payload)

        assert first_response.status_code == 202
        assert second_response.status_code == 202
        first = first_response.json()
        second = second_response.json()
        assert first["id"] != second["id"]
        assert first["event_id"] == "same-button-url"
        assert second["event_id"] == "same-button-url"


def test_capture_event_id_is_optional() -> None:
    with TestClient(app) as client:
        session_response = client.post("/session/start", json={"video_id": "optional123xyz"})
        assert session_response.status_code == 200

        capture_response = client.post(
            "/capture",
            json={
                "advertiser_id": "redbull",
                "ad_label": "30s mid-roll",
            },
        )

        assert capture_response.status_code == 202
        assert capture_response.json()["event_id"].startswith("capture-")


def test_quick_capture_url_creates_capture(monkeypatch) -> None:
    monkeypatch.setattr(capture_routes.capture_service, "run_capture", _noop_capture)

    with TestClient(app) as client:
        session_response = client.post("/session/start", json={"video_id": "quick123xyz"})
        assert session_response.status_code == 200

        capture_response = client.get(
            "/capture/quick"
            "?advertiser_id=hoka"
            "&event_id=WSER2026"
            "&ad_label=30sec%20fly%20ad"
            "&note=none"
        )

        assert capture_response.status_code == 202
        body = capture_response.json()
        assert body["event_id"] == "WSER2026"

        db = SessionLocal()
        try:
            capture = db.get(Capture, body["id"])
            assert capture is not None
            assert capture.advertiser_id == "hoka"
            assert capture.ad_label == "30sec fly ad"
            assert capture.note == "none"
            assert capture.window_seconds == settings.capture_window_seconds
        finally:
            db.close()


def test_once_capture_url_creates_single_reading_capture(monkeypatch) -> None:
    monkeypatch.setattr(capture_routes.capture_service, "run_capture", _noop_capture)

    with TestClient(app) as client:
        session_response = client.post("/session/start", json={"video_id": "once123xyz"})
        assert session_response.status_code == 200

        capture_response = client.get(
            "/capture/once"
            "?advertiser_id=hoka"
            "&event_id=WSER2026"
            "&ad_label=single%20reading"
        )

        assert capture_response.status_code == 202
        body = capture_response.json()
        assert body["event_id"] == "WSER2026"

        db = SessionLocal()
        try:
            capture = db.get(Capture, body["id"])
            assert capture is not None
            assert capture.window_seconds == 0
        finally:
            db.close()
