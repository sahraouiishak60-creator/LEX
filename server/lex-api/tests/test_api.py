import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models import PlanRequest, EditPlan, Scene
from app.planner import _normalize_plan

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


def test_normalize_plan_duration_and_settings():
    request = PlanRequest(
        prompt="Create a documentary about technology",
        language="ar",
        aspect_ratio="9:16",
        target_seconds=60
    )

    plan = EditPlan(
        title="Technology",
        language="en",
        aspect_ratio="16:9",
        target_seconds=30,
        narration_style="documentary",
        music_mood="cinematic",
        scenes=[
            Scene(
                index=8,
                duration_seconds=10,
                visual_query="old mobile phones",
                narration="Opening scene"
            ),
            Scene(
                index=3,
                duration_seconds=20,
                visual_query="modern smartphones",
                narration="Ending scene"
            )
        ]
    )

    result = _normalize_plan(plan, request)

    assert result.target_seconds == 60
    assert result.language == "ar"
    assert result.aspect_ratio == "9:16"
    assert [scene.index for scene in result.scenes] == [1, 2]

    total = sum(scene.duration_seconds for scene in result.scenes)
    assert total == 60


def test_normalize_plan_rejects_empty_visual_query():
    request = PlanRequest(
        prompt="A documentary about technology",
        target_seconds=60
    )

    plan = EditPlan(
        title="Test",
        language="ar",
        aspect_ratio="9:16",
        target_seconds=60,
        narration_style="documentary",
        music_mood="cinematic",
        scenes=[
            Scene(
                index=1,
                duration_seconds=60,
                visual_query="   "
            )
        ]
    )

    with pytest.raises(ValueError):
        _normalize_plan(plan, request)


def test_normalize_plan_rejects_zero_duration():
    request = PlanRequest(
        prompt="A documentary about technology",
        target_seconds=60
    )

    plan = EditPlan(
        title="Test",
        language="ar",
        aspect_ratio="9:16",
        target_seconds=60,
        narration_style="documentary",
        music_mood="cinematic",
        scenes=[
            Scene(
                index=1,
                duration_seconds=0,
                visual_query="technology footage"
            )
        ]
    )

    with pytest.raises(ValueError):
        _normalize_plan(plan, request)
