from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_plan_fallback():
    response = client.post("/api/v1/plan", json={
        "prompt": "فيديو عن تاريخ الهواتف",
        "language": "ar",
        "aspect_ratio": "9:16",
        "target_seconds": 60
    })
    assert response.status_code == 200
    data = response.json()
    assert data["scenes"]
    assert data["target_seconds"] == 60

def test_empty_media_query_rejected():
    response = client.get("/api/v1/media/search?q=&kind=video")
    assert response.status_code == 400
