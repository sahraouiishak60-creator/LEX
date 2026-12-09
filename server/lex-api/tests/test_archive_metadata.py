from app.main import search_internet_archive


def test_archive_results_include_preview_and_metadata(monkeypatch):
    responses = [
        {
            "response": {
                "docs": [
                    {
                        "identifier": "test-video-123",
                        "title": "Test Video",
                    }
                ]
            }
        },
        {
            "metadata": {
                "creator": "Test Creator",
                "description": "A test video",
                "rights": "Public Domain",
                "licenseurl": "https://example.com/license",
            },
            "files": [
                {
                    "name": "video.mp4",
                    "format": "MPEG4",
                    "size": "2048000",
                    "width": "1280",
                    "height": "720",
                }
            ],
        },
    ]

    def fake_request_json(url, timeout=25):
        return responses.pop(0)

    monkeypatch.setattr(
        "app.main.request_json",
        fake_request_json,
    )

    results = search_internet_archive(
        "test",
        "video",
        5,
    )

    assert len(results) == 1

    item = results[0]

    assert item["title"] == "Test Video"
    assert item["thumbnail"] == (
        "https://archive.org/services/img/test-video-123"
    )
    assert item["author"] == "Test Creator"
    assert item["description"] == "A test video"
    assert item["license"] == "Public Domain"
    assert item["license_url"] == "https://example.com/license"
    assert item["mime_type"] == "video/mp4"
    assert item["format"] == "MPEG4"
    assert item["bytes"] == 2048000
    assert item["width"] == "1280"
    assert item["height"] == "720"
