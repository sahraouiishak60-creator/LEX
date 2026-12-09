
from app import main, media
from fastapi.testclient import TestClient
from fastapi import HTTPException


client = TestClient(main.app)


class FakeResponse:
    def __init__(self, content):
        self.content = content
        self.position = 0

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, size=-1):
        if self.position >= len(self.content):
            return b""

        chunk = self.content[self.position:self.position + size]
        self.position += len(chunk)
        return chunk


def test_download_asset_saves_file_and_metadata(monkeypatch, tmp_path):
    content = b"LEX test media content"
    saved_metadata = {}

    monkeypatch.setattr(media, "ASSETS", tmp_path)

    def fake_urlopen(request, timeout=90):
        return FakeResponse(content)

    def fake_save_json(folder, data, name=None):
        saved_metadata["folder"] = folder
        saved_metadata["data"] = data
        saved_metadata["name"] = name
        return name

    monkeypatch.setattr(media.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(media, "save_json", fake_save_json)

    item = {
        "title": "Test video",
        "source_url": "https://source.example/video",
        "download_url": "https://media.example/video.mp4",
        "license": "CC0",
        "author": "Test author",
        "media_type": "video",
    }

    result = media.download_asset(item)
    saved_file = tmp_path / result["filename"]

    assert saved_file.exists()
    assert saved_file.read_bytes() == content
    assert result["bytes"] == len(content)
    assert result["title"] == "Test video"
    assert result["media_type"] == "video"
    assert result["id"]
    assert saved_metadata["name"] == result["id"]
    assert saved_metadata["data"]["filename"] == result["filename"]


def test_media_download_api_returns_saved_asset(monkeypatch):
    expected = {
        "id": "test-asset-123",
        "filename": "test-asset-123.mp4",
        "bytes": 2048,
        "title": "Test video",
        "media_type": "video",
    }

    captured = {}

    def fake_download(payload):
        captured.update(payload)
        return expected

    monkeypatch.setattr(main, "download_asset", fake_download)

    response = client.post(
        "/api/v1/media/download",
        json={
            "title": "Test video",
            "source_url": "https://source.example/video",
            "download_url": "https://media.example/video.mp4",
            "media_type": "video",
            "license": "CC0",
        }
    )

    assert response.status_code == 200
    assert response.json() == expected
    assert captured["title"] == "Test video"


def test_media_download_rejects_missing_metadata():
    response = client.post(
        "/api/v1/media/download",
        json={
            "title": "Incomplete video",
            "download_url": "https://media.example/video.mp4",
        }
    )

    assert response.status_code == 400


def test_media_download_returns_error_when_download_fails(monkeypatch):
    def fake_download(payload):
        raise RuntimeError("Simulated download failure")

    monkeypatch.setattr(main, "download_asset", fake_download)

    response = client.post(
        "/api/v1/media/download",
        json={
            "title": "Test video",
            "source_url": "https://source.example/video",
            "download_url": "https://media.example/video.mp4",
            "media_type": "video",
        }
    )

    assert response.status_code == 502
    assert "Download failed" in response.json()["detail"]


def test_media_library_lists_saved_assets(monkeypatch):
    assets = [
        {
            "id": "asset-001",
            "filename": "video.mp4",
            "title": "Test video",
            "media_type": "video",
        }
    ]

    monkeypatch.setattr(main, "list_json", lambda folder: assets)

    response = client.get("/api/v1/media/library")

    assert response.status_code == 200
    data = response.json()

    assert data["count"] == 1
    assert data["assets"][0]["title"] == "Test video"
    assert data["assets"][0]["preview_url"] == (
        "/api/v1/media/assets/asset-001"
    )
    assert data["assets"][0]["download_url_local"] == (
        "/api/v1/media/assets/asset-001"
    )


def test_media_library_skips_invalid_asset_entries(monkeypatch):
    assets = [
        {"id": "../outside", "filename": "video.mp4"},
        {"id": "asset-002", "filename": "../outside.mp4"},
        {"title": "Missing identifiers"},
    ]

    monkeypatch.setattr(main, "list_json", lambda folder: assets)

    response = client.get("/api/v1/media/library")

    assert response.status_code == 200
    assert response.json()["count"] == 0


def test_media_asset_preview_returns_file(monkeypatch, tmp_path):
    asset_id = "preview-test-001"
    filename = "preview.mp4"
    content = b"LEX preview video content"

    (tmp_path / filename).write_bytes(content)

    metadata = {
        "id": asset_id,
        "filename": filename,
        "title": "Preview test",
        "media_type": "video",
    }

    import json
    (tmp_path / f"{asset_id}.json").write_text(
        json.dumps(metadata),
        encoding="utf-8",
    )

    monkeypatch.setattr(main, "ASSETS", tmp_path)

    response = client.get(
        f"/api/v1/media/assets/{asset_id}"
    )

    assert response.status_code == 200
    assert response.content == content
    assert response.headers["content-type"].startswith("video/mp4")
    assert "inline" in response.headers.get("content-disposition", "")


def test_media_asset_preview_returns_404_for_missing_asset(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "ASSETS", tmp_path)

    response = client.get(
        "/api/v1/media/assets/does-not-exist"
    )

    assert response.status_code == 404


def test_media_asset_preview_rejects_path_traversal():
    try:
        main.safe_asset_path("../outside")
        assert False, "Expected invalid asset ID to be rejected"
    except HTTPException as exc:
        assert exc.status_code == 400
