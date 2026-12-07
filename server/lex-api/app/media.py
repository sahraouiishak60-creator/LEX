import json, urllib.parse, urllib.request, uuid
from pathlib import Path
from .storage import ASSETS, save_json
from .config import settings

API = "https://commons.wikimedia.org/w/api.php"
UA = "LEX-VideoEditor/0.1 (media discovery; contact: admin@example.invalid)"

def search_commons(query: str, media_type: str = "video", limit: int = 12):
    mime = {"video": "video", "image": "image", "audio": "audio"}.get(media_type, "video")
    params = {
        "action": "query", "format": "json", "generator": "search",
        "gsrsearch": f"{query} filetype:{mime}", "gsrnamespace": 6,
        "gsrlimit": min(max(limit, 1), 20),
        "prop": "imageinfo", "iiprop": "url|extmetadata", "iiurlwidth": 960
    }
    url = API + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.loads(r.read().decode("utf-8"))
    pages = data.get("query", {}).get("pages", {})
    results = []
    for page in pages.values():
        info = (page.get("imageinfo") or [{}])[0]
        meta = info.get("extmetadata") or {}
        def val(key):
            raw = meta.get(key, {}).get("value", "")
            return str(raw).replace("<", "").replace(">", "")[:500]
        media_url = info.get("url")
        if not media_url:
            continue
        results.append({
            "title": page.get("title", ""),
            "source_url": info.get("descriptionurl", ""),
            "download_url": media_url,
            "license": val("LicenseShortName") or "راجع صفحة الملف",
            "author": val("Artist") or "غير محدد",
            "media_type": media_type
        })
    return results

def download_asset(item: dict):
    ext = Path(urllib.parse.urlparse(item["download_url"]).path).suffix[:10] or ".bin"
    asset_id = str(uuid.uuid4())
    dest = ASSETS / f"{asset_id}{ext}"
    req = urllib.request.Request(item["download_url"], headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=90) as response, dest.open("wb") as out:
        total = 0
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk: break
            total += len(chunk)
            if total > settings.max_upload_mb * 1024 * 1024:
                dest.unlink(missing_ok=True)
                raise ValueError("Asset exceeds configured download limit.")
            out.write(chunk)
    meta = {**item, "id": asset_id, "filename": dest.name, "bytes": dest.stat().st_size}
    save_json(ASSETS, meta, asset_id)
    return meta
