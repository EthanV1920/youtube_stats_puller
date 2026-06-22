from fastapi.testclient import TestClient

from app.main import app


def test_start_and_get_current_session() -> None:
    with TestClient(app) as client:
        create_response = client.post("/session/start", json={"video_id": "abc123xyz"})
        assert create_response.status_code == 200
        created = create_response.json()
        assert created["video_id"] == "abc123xyz"
        assert created["status"] == "active"

        current_response = client.get("/session/current")
        assert current_response.status_code == 200
        current = current_response.json()
        assert current["id"] == created["id"]
        assert current["video_id"] == "abc123xyz"
