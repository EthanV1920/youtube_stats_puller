from fastapi.testclient import TestClient

from app.main import app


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
