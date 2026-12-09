
from app import main


def test_openverse_image_search(monkeypatch):
    captured = {}

    def fake_request_json(url, timeout=25):
        captured["url"] = url
        return {
            "results": [
                {
                    "title": "Test image",
                    "url": "https://media.example/image.jpg",
                    "foreign_landing_url": "https://source.example/image",
                    "license": "cc0",
                    "license_version": "1.0",
                    "license_url": "https://license.example/cc0",
                    "creator": "Test author",
                    "provider": "Test provider",
                    "thumbnail": "https://media.example/thumb.jpg",
                },
                {
                    "title": "Invalid result",
                    "url": None,
                    "foreign_landing_url": "https://source.example/invalid",
                },
            ]
        }

    monkeypatch.setattr(main, "request_json", fake_request_json)

    results = main.search_openverse("nature", "image", 5)

    assert len(results) == 1
    assert results[0]["title"] == "Test image"
    assert results[0]["provider"] == "Test provider"
    assert results[0]["license"] == "cc0"
    assert "api.openverse.org/v1/images/" in captured["url"]


def test_internet_archive_video_search(monkeypatch):
    calls = []

    def fake_request_json(url, timeout=25):
        calls.append(url)

        if "advancedsearch.php" in url:
            return {
                "response": {
                    "docs": [
                        {
                            "identifier": "sample-video",
                            "title": "Sample video",
                        }
                    ]
                }
            }

        if "archive.org/metadata/" in url:
            return {
                "metadata": {
                    "creator": "Test creator",
                    "rights": "Public Domain",
                    "licenseurl": "https://example.com/license",
                },
                "files": [
                    {"name": "sample.mp4"},
                    {"name": "sample.txt"},
                ],
            }

        raise AssertionError("Unexpected URL: " + url)

    monkeypatch.setattr(main, "request_json", fake_request_json)

    results = main.search_internet_archive("history", "video", 3)

    assert len(results) == 1
    assert results[0]["title"] == "Sample video"
    assert results[0]["provider"] == "Internet Archive"
    assert results[0]["media_type"] == "video"
    assert results[0]["license"] == "Public Domain"
    assert results[0]["download_url"].endswith("/sample.mp4")
    assert len(calls) == 2


def test_search_all_sources_combines_and_deduplicates(monkeypatch):
    monkeypatch.setattr(
        main,
        "search_commons",
        lambda *args: [
            {
                "title": "Commons item",
                "download_url": "https://example.com/shared.mp4",
                "provider": "Commons",
            }
        ],
    )

    monkeypatch.setattr(
        main,
        "search_openverse",
        lambda *args: [
            {
                "title": "Openverse item",
                "download_url": "https://example.com/openverse.mp3",
                "provider": "Openverse",
            }
        ],
    )

    monkeypatch.setattr(
        main,
        "search_internet_archive",
        lambda *args: [
            {
                "title": "Duplicate item",
                "download_url": "https://example.com/shared.mp4",
                "provider": "Archive",
            }
        ],
    )

    result = main.search_all_sources("test", "video", 5)

    assert len(result["results"]) == 2
    assert result["sources_failed"] == []
    assert set(result["sources_checked"]) == {
        "commons",
        "openverse",
        "archive",
    }


def test_search_all_sources_records_provider_failure(monkeypatch):
    monkeypatch.setattr(
        main,
        "search_commons",
        lambda *args: (_ for _ in ()).throw(RuntimeError("Provider error")),
    )

    monkeypatch.setattr(
        main,
        "search_openverse",
        lambda *args: [
            {
                "title": "Working result",
                "download_url": "https://example.com/image.jpg",
            }
        ],
    )

    monkeypatch.setattr(
        main,
        "search_internet_archive",
        lambda *args: [],
    )

    result = main.search_all_sources("test", "image", 5)

    assert len(result["results"]) == 1
    assert "commons" in result["sources_failed"]


def test_media_search_api_uses_unified_search(monkeypatch):
    captured = {}

    def fake_search(query, kind, limit, source):
        captured.update({
            "query": query,
            "kind": kind,
            "limit": limit,
            "source": source,
        })
        return {
            "results": [{"title": "Test result"}],
            "sources_checked": ["openverse"],
            "sources_failed": [],
        }

    monkeypatch.setattr(main, "search_all_sources", fake_search)

    from fastapi.testclient import TestClient

    client = TestClient(main.app)
    response = client.get(
        "/api/v1/media/search?q=nature&kind=image&limit=4&source=openverse"
    )

    assert response.status_code == 200
    assert response.json()["results"][0]["title"] == "Test result"
    assert captured == {
        "query": "nature",
        "kind": "image",
        "limit": 4,
        "source": "openverse",
    }


def test_media_search_rejects_invalid_source():
    from fastapi.testclient import TestClient

    client = TestClient(main.app)
    response = client.get(
        "/api/v1/media/search?q=nature&source=unknown"
    )

    assert response.status_code == 400
