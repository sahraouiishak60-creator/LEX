from app import main, media
from fastapi.testclient import TestClient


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
