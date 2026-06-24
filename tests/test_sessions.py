from fastapi.testclient import TestClient

from app.main import app


def test_start_and_get_current_session() -> None:
    with TestClient(app) as client:
        create_response = client.post(
            "/session/start",
            json={
                "video_id": "abc123xyz",
                "google_sheet_id": "sheet123456789",
            },
        )
        assert create_response.status_code == 200
        created = create_response.json()
        assert created["video_id"] == "abc123xyz"
        assert created["google_sheet_id"] == "sheet123456789"
        assert created["status"] == "active"

        current_response = client.get("/session/current")
        assert current_response.status_code == 200
        current = current_response.json()
        assert current["id"] == created["id"]
        assert current["video_id"] == "abc123xyz"
        assert current["google_sheet_id"] == "sheet123456789"


def test_end_current_session() -> None:
    with TestClient(app) as client:
        create_response = client.post("/session/start", json={"video_id": "end123xyz"})
        assert create_response.status_code == 200

        end_response = client.post("/session/end")
        assert end_response.status_code == 200
        ended = end_response.json()
        assert ended["status"] == "ended"
        assert ended["ended_at"] is not None

        current_response = client.get("/session/current")
        assert current_response.status_code == 404
        assert current_response.json()["detail"] == "No active session."


def test_capture_requires_active_session() -> None:
    with TestClient(app) as client:
        create_response = client.post("/session/start", json={"video_id": "capture123xyz"})
        assert create_response.status_code == 200

        end_response = client.post("/session/end")
        assert end_response.status_code == 200

        capture_response = client.post(
            "/capture",
            json={
                "advertiser_id": "redbull",
                "event_id": "no-active-session-test",
            },
        )
        assert capture_response.status_code == 409
        assert capture_response.json()["detail"] == "No active stream session."
