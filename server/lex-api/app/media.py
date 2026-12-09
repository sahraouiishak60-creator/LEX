
import html
import json
import re
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

from .storage import ASSETS, save_json
from .config import settings

API = "https://commons.wikimedia.org/w/api.php"
UA = "LEX-VideoEditor/0.3 (media discovery)"


def _clean_metadata(value, limit=1000):
    """Convert Wikimedia HTML metadata into safe plain text."""
    if not value:
        return ""
    text = re.sub(r"<[^>]*>", " ", str(value))
    text = html.unescape(text)
    return " ".join(text.split())[:limit]


def search_commons(query: str, media_type: str = "video", limit: int = 12):
    mime = {
        "video": "video",
        "image": "image",
        "audio": "audio",
    }.get(media_type)

    if not mime:
        return []

    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": f"{query[:200]} filetype:{mime}",
        "gsrnamespace": 6,
        "gsrlimit": min(max(int(limit), 1), 20),
        "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": 960,
    }

    url = API + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA})

    with urllib.request.urlopen(req, timeout=30) as response:
        data = json.loads(response.read().decode("utf-8"))

    pages = data.get("query", {}).get("pages", {})
    results = []

    for page in pages.values():
        info = (page.get("imageinfo") or [{}])[0]
        meta = info.get("extmetadata") or {}

        def meta_value(key, limit=1000):
            entry = meta.get(key) or {}
            return _clean_metadata(entry.get("value"), limit)

        media_url = info.get("url")
        source_url = info.get("descriptionurl")

        if not media_url or not source_url:
            continue

        results.append({
            "title": page.get("title", ""),
            "source_url": source_url,
            "download_url": media_url,
            "thumbnail": info.get("thumburl") or media_url,
            "license": meta_value("LicenseShortName", 200) or "راجع صفحة الملف",
            "license_version": meta_value("License", 200) or None,
            "license_url": meta_value("LicenseUrl", 500) or None,
            "author": meta_value("Artist", 500) or "غير محدد",
            "description": meta_value("ImageDescription", 1000) or None,
            "provider": "Wikimedia Commons",
            "media_type": media_type,
            "mime_type": info.get("mime"),
            "width": info.get("width"),
            "height": info.get("height"),
            "bytes": info.get("size"),
        })

    return results


def download_asset(item: dict):
    ext = Path(
        urllib.parse.urlparse(item["download_url"]).path
    ).suffix[:10] or ".bin"

    asset_id = str(uuid.uuid4())
    dest = ASSETS / f"{asset_id}{ext}"

    req = urllib.request.Request(
        item["download_url"],
        headers={"User-Agent": UA},
    )

    with urllib.request.urlopen(req, timeout=90) as response, dest.open("wb") as out:
        total = 0

        while True:
            chunk = response.read(1024 * 1024)

            if not chunk:
                break

            total += len(chunk)

            if total > settings.max_upload_mb * 1024 * 1024:
                dest.unlink(missing_ok=True)
                raise ValueError("Asset exceeds configured download limit.")

            out.write(chunk)

    meta = {
        **item,
        "id": asset_id,
        "filename": dest.name,
        "bytes": dest.stat().st_size,
    }

    save_json(ASSETS, meta, asset_id)
    return meta
