import pytest
from fastapi.testclient import TestClient

from app import main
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


def test_plan_with_media_searches_first_six_scenes(monkeypatch):
    scenes = [
        Scene(
            index=i,
            duration_seconds=10,
            visual_query=f"scene query {i}",
            narration=f"Narration {i}"
        )
        for i in range(1, 9)
    ]

    fake_plan = EditPlan(
        title="Test video",
        language="ar",
        aspect_ratio="9:16",
        target_seconds=80,
        narration_style="documentary",
        music_mood="cinematic",
        scenes=scenes
    )

    monkeypatch.setattr(
        main,
        "create_plan",
        lambda request: fake_plan
    )

    calls = []

    def fake_search(query, kind="video", limit=5, source="all"):
        calls.append((query, kind, limit, source))
        return {
            "results": [
                {
                    "title": f"Result for {query}",
                    "download_url": f"https://example.com/{kind}/{query.replace(' ', '-')}",
                    "provider": "Test provider"
                }
            ],
            "sources_checked": ["commons"],
            "sources_failed": []
        }

    monkeypatch.setattr(main, "search_all_sources", fake_search)

    response = client.post(
        "/api/v1/plan/with-media",
        json={
            "prompt": "فيديو تجريبي عن التكنولوجيا",
            "language": "ar",
            "aspect_ratio": "9:16",
            "target_seconds": 80
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["plan"]["scenes"]) == 8
    assert len(data["scene_media"]) == 6
    assert data["media_search_limited"] is True

    # Every selected scene should receive video and image suggestions.
    assert len(calls) == 12

    for scene in data["scene_media"]:
        assert scene["videos"]
        assert scene["images"]
        assert scene["scene_index"] <= 6

    assert calls[0][1] == "video"
    assert calls[1][1] == "image"


def test_plan_with_media_returns_sources_and_results(monkeypatch):
    fake_plan = EditPlan(
        title="Short test",
        language="ar",
        aspect_ratio="9:16",
        target_seconds=20,
        narration_style="documentary",
        music_mood="cinematic",
        scenes=[
            Scene(
                index=1,
                duration_seconds=10,
                visual_query="ocean waves"
            ),
            Scene(
                index=2,
                duration_seconds=10,
                visual_query="mountain landscape"
            )
        ]
    )

    monkeypatch.setattr(
        main,
        "create_plan",
        lambda request: fake_plan
    )

    def fake_search(query, kind="video", limit=5, source="all"):
        return {
            "results": [
                {
                    "title": f"{kind} for {query}",
                    "download_url": f"https://example.com/{kind}.mp4",
                    "provider": "Test"
                }
            ],
            "sources_checked": ["commons", "openverse"],
            "sources_failed": []
        }

    monkeypatch.setattr(main, "search_all_sources", fake_search)

    response = client.post(
        "/api/v1/plan/with-media",
        json={
            "prompt": "فيديو عن الطبيعة",
            "language": "ar",
            "aspect_ratio": "9:16",
            "target_seconds": 20
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["scene_media"]) == 2
    assert data["media_search_limited"] is False
    assert data["scene_media"][0]["query"] == "ocean waves"
    assert data["scene_media"][0]["videos"][0]["provider"] == "Test"
    assert data["scene_media"][0]["images"][0]["provider"] == "Test"
