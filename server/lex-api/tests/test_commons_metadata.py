
from unittest.mock import patch

from app import media


def test_commons_results_include_preview_and_license_metadata():
    response = {
        "query": {
            "pages": {
                "1": {
                    "title": "File:Test video.mp4",
                    "imageinfo": [{
                        "url": "https://upload.wikimedia.org/test.mp4",
                        "descriptionurl": "https://commons.wikimedia.org/wiki/File:Test_video.mp4",
                        "thumburl": "https://upload.wikimedia.org/thumb/test.jpg",
                        "mime": "video/mp4",
                        "width": 1280,
                        "height": 720,
                        "size": 2048000,
                        "extmetadata": {
                            "LicenseShortName": {"value": "CC BY-SA 4.0"},
                            "License": {"value": "Creative Commons Attribution Share Alike 4.0"},
                            "LicenseUrl": {"value": "https://creativecommons.org/licenses/by-sa/4.0/"},
                            "Artist": {"value": "Test Author"},
                            "ImageDescription": {"value": "<p>Test description</p>"},
                        },
                    }],
                }
            }
        }
    }

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            import json
            return json.dumps(response).encode("utf-8")

    with patch("app.media.urllib.request.urlopen", return_value=FakeResponse()):
        results = media.search_commons("test", "video", 5)

    assert len(results) == 1
    item = results[0]

    assert item["provider"] == "Wikimedia Commons"
    assert item["thumbnail"].endswith("test.jpg")
    assert item["author"] == "Test Author"
    assert item["license"] == "CC BY-SA 4.0"
    assert item["width"] == 1280
    assert item["height"] == 720
    assert item["mime_type"] == "video/mp4"
    assert item["bytes"] == 2048000
    assert item["description"] == "Test description"


def test_commons_skips_items_without_required_urls():
    response = {
        "query": {
            "pages": {
                "1": {
                    "title": "File:Missing.mp4",
                    "imageinfo": [{
                        "url": None,
                        "descriptionurl": None,
                        "extmetadata": {},
                    }],
                }
            }
        }
    }

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            import json
            return json.dumps(response).encode("utf-8")

    with patch("app.media.urllib.request.urlopen", return_value=FakeResponse()):
        results = media.search_commons("test", "video", 5)

    assert results == []


def test_commons_rejects_unsupported_media_type():
    assert media.search_commons("test", "document", 5) == []
