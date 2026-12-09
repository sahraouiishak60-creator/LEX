import json
import mimetypes
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware

from .storage import OUTPUTS, ASSETS, read_json, list_json
from .config import settings
from .models import PlanRequest, RenderRequest
from .planner import create_plan
from .media import search_commons, download_asset
from .tts import generate_magpie
from .render import render_project


app = FastAPI(title=settings.app_name, version="0.3.0")

origins = [
    x.strip()
    for x in settings.cors_origins.split(",")
    if x.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


# --------------------------------------------------
# General helpers
# --------------------------------------------------

def request_json(url: str, timeout: int = 25):
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "LEX-VideoEditor/0.3 (media search)"
        },
    )

    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def normalize_limit(limit: int) -> int:
    return min(max(int(limit), 1), 10)


def safe_asset_path(asset_id: str):
    if (
        not asset_id
        or Path(asset_id).name != asset_id
        or asset_id in {".", ".."}
    ):
        raise HTTPException(400, "Invalid asset ID.")

    metadata = read_json(ASSETS, asset_id)

    if not metadata:
        raise HTTPException(404, "Asset not found.")

    filename = metadata.get("filename", "")

    if (
        not filename
        or Path(filename).name != filename
        or filename in {".", ".."}
    ):
        raise HTTPException(404, "Invalid asset metadata.")

    path = ASSETS / filename

    if not path.is_file():
        raise HTTPException(404, "Asset file not found.")

    return metadata, path


# --------------------------------------------------
# Openverse search
# Supports images and audio
# --------------------------------------------------

def search_openverse(query: str, kind: str, limit: int = 5):
    if kind not in {"image", "audio"}:
        return []

    endpoint = (
        "https://api.openverse.org/v1/images/"
        if kind == "image"
        else "https://api.openverse.org/v1/audio/"
    )

    params = urllib.parse.urlencode({
        "q": query[:200],
        "page_size": normalize_limit(limit),
        "mature": "false",
    })

    data = request_json(endpoint + "?" + params)
    results = []

    for item in data.get("results", []):
        media_url = item.get("url")
        source_url = item.get("foreign_landing_url")

        if not media_url or not source_url:
            continue

        results.append({
            "title": item.get("title") or "Untitled",
            "source_url": source_url,
            "download_url": media_url,
            "license": item.get("license") or "Unknown",
            "license_version": item.get("license_version"),
            "license_url": item.get("license_url"),
            "author": item.get("creator") or "Unknown",
            "provider": item.get("provider") or "Openverse",
            "media_type": kind,
            "thumbnail": item.get("thumbnail"),
        })

    return results


# --------------------------------------------------
# Internet Archive search
# Includes preview and file metadata
# --------------------------------------------------

def search_internet_archive(query: str, kind: str, limit: int = 5):
    media_types = {
        "video": ("movies", (".mp4", ".ogv", ".webm")),
        "audio": ("audio", (".mp3", ".ogg", ".flac", ".wav")),
        "image": ("image", (".jpg", ".jpeg", ".png")),
    }

    if kind not in media_types:
        return []

    archive_type, extensions = media_types[kind]

    params = urllib.parse.urlencode([
        ("q", f"{query} AND mediatype:{archive_type}"),
        ("fl[]", "identifier"),
        ("fl[]", "title"),
        ("rows", str(normalize_limit(limit))),
        ("page", "1"),
        ("output", "json"),
    ])

    search_url = (
        "https://archive.org/advancedsearch.php?" + params
    )

    data = request_json(search_url)
    documents = data.get("response", {}).get("docs", [])

    results = []

    for document in documents:
        identifier = document.get("identifier")

        if not identifier:
            continue

        try:
            encoded_id = urllib.parse.quote(identifier, safe="")

            metadata_url = (
                "https://archive.org/metadata/" + encoded_id
            )

            metadata = request_json(metadata_url, timeout=20)
            metadata_info = metadata.get("metadata", {})
            files = metadata.get("files", [])

            selected_file = None

            for file_info in files:
                filename = file_info.get("name", "").lower()

                if filename.endswith(extensions):
                    selected_file = file_info
                    break

            if not selected_file:
                continue

            filename = selected_file.get("name")

            if not filename:
                continue

            encoded_filename = urllib.parse.quote(
                filename,
                safe="/",
            )

            download_url = (
                "https://archive.org/download/"
                + encoded_id
                + "/"
                + encoded_filename
            )

            source_url = (
                "https://archive.org/details/" + encoded_id
            )

            thumbnail_url = (
                "https://archive.org/services/img/" + encoded_id
            )

            license_url = (
                metadata_info.get("licenseurl")
                or metadata_info.get("license_url")
            )

            file_size = selected_file.get("size")

            try:
                file_size = int(file_size) if file_size else None
            except (TypeError, ValueError):
                file_size = None

            file_format = selected_file.get("format")
            mime_type = mimetypes.guess_type(filename)[0]

            if not mime_type:
                mime_type = (
                    "video/mp4" if kind == "video"
                    else "audio/mpeg" if kind == "audio"
                    else "image/jpeg"
                )

            results.append({
                "title": document.get("title") or filename,
                "source_url": source_url,
                "download_url": download_url,
                "thumbnail": thumbnail_url,
                "license": (
                    metadata_info.get("rights")
                    or "راجع صفحة المصدر قبل الاستخدام"
                ),
                "license_version": None,
                "license_url": license_url,
                "author": (
                    metadata_info.get("creator")
                    or "غير محدد"
                ),
                "description": metadata_info.get("description"),
                "provider": "Internet Archive",
                "media_type": kind,
                "mime_type": mime_type,
                "format": file_format,
                "width": selected_file.get("width"),
                "height": selected_file.get("height"),
                "bytes": file_size,
            })

        except Exception:
            continue

    return results


# --------------------------------------------------
# Unified multi-provider search
# --------------------------------------------------

def search_all_sources(
    query: str,
    kind: str = "video",
    limit: int = 5,
    source: str = "all",
):
    providers = {
        "commons": lambda: search_commons(query, kind, limit),
        "openverse": lambda: search_openverse(query, kind, limit),
        "archive": lambda: search_internet_archive(query, kind, limit),
    }

    if source != "all":
        if source not in providers:
            raise ValueError("Unsupported media source.")

        selected = {source: providers[source]}
    else:
        selected = providers

    results = []
    errors = []

    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = {
            name: executor.submit(function)
            for name, function in selected.items()
        }

        for name, future in futures.items():
            try:
                results.extend(future.result())
            except Exception:
                errors.append(name)

    unique_results = []
    seen_urls = set()

    for item in results:
        url = item.get("download_url")

        if url and url not in seen_urls:
            seen_urls.add(url)
            unique_results.append(item)

    return {
        "results": unique_results[:normalize_limit(limit) * 3],
        "sources_checked": list(selected.keys()),
        "sources_failed": errors,
    }


# --------------------------------------------------
# Health
# --------------------------------------------------

@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "LEX Server",
        "version": "0.3.0",
    }


# --------------------------------------------------
# Planning
# --------------------------------------------------

@app.post(settings.api_prefix + "/plan")
def plan(req: PlanRequest):
    try:
        return create_plan(req).model_dump()
    except Exception as exc:
        raise HTTPException(500, str(exc))


# --------------------------------------------------
# Plan with real media suggestions
# --------------------------------------------------

@app.post(settings.api_prefix + "/plan/with-media")
def plan_with_media(req: PlanRequest):
    try:
        edit_plan = create_plan(req)

        selected_scenes = edit_plan.scenes[:6]
        scene_media = []

        for scene in selected_scenes:
            video_data = search_all_sources(
                scene.visual_query,
                kind="video",
                limit=3,
            )

            image_data = search_all_sources(
                scene.visual_query,
                kind="image",
                limit=3,
            )

            scene_media.append({
                "scene_index": scene.index,
                "query": scene.visual_query,
                "videos": video_data["results"],
                "images": image_data["results"],
                "video_sources_failed": video_data["sources_failed"],
                "image_sources_failed": image_data["sources_failed"],
            })

        return {
            "plan": edit_plan.model_dump(),
            "scene_media": scene_media,
            "media_search_limited": len(edit_plan.scenes) > 6,
            "message": (
                "Only the first six scenes received automatic media "
                "suggestions. Other scenes can be searched separately."
            ),
        }

    except Exception as exc:
        raise HTTPException(500, str(exc))


# --------------------------------------------------
# Search media
# --------------------------------------------------

@app.get(settings.api_prefix + "/media/search")
def media_search(
    q: str,
    kind: str = "video",
    limit: int = 12,
    source: str = "all",
):
    if not q.strip():
        raise HTTPException(400, "Search query is required.")

    if kind not in {"video", "image", "audio"}:
        raise HTTPException(400, "Unsupported media kind.")

    if source not in {"all", "commons", "openverse", "archive"}:
        raise HTTPException(400, "Unsupported media source.")

    try:
        return search_all_sources(
            q,
            kind,
            limit,
            source,
        )
    except Exception as exc:
        raise HTTPException(
            502,
            f"Media provider error: {exc}",
        )


# --------------------------------------------------
# Download selected media
# --------------------------------------------------

@app.post(settings.api_prefix + "/media/download")
def media_download(payload: dict):
    required = {
        "title",
        "source_url",
        "download_url",
        "media_type",
    }

    if not required.issubset(payload):
        raise HTTPException(
            400,
            "Missing media metadata.",
        )

    try:
        return download_asset(payload)
    except Exception as exc:
        raise HTTPException(
            502,
            f"Download failed: {exc}",
        )


# --------------------------------------------------
# Saved media library
# --------------------------------------------------

@app.get(settings.api_prefix + "/media/library")
def media_library():
    assets = list_json(ASSETS)
    results = []

    for item in assets:
        asset_id = item.get("id")
        filename = item.get("filename")

        if not asset_id or not filename:
            continue

        if (
            Path(str(asset_id)).name != str(asset_id)
            or Path(str(filename)).name != str(filename)
        ):
            continue

        media_item = dict(item)
        media_item["preview_url"] = (
            settings.api_prefix + "/media/assets/" + str(asset_id)
        )
        media_item["download_url_local"] = media_item["preview_url"]

        results.append(media_item)

    results.sort(
        key=lambda item: str(item.get("id", "")),
        reverse=True,
    )

    return {
        "count": len(results),
        "assets": results,
    }


# --------------------------------------------------
# Open or preview saved media
# --------------------------------------------------

@app.get(settings.api_prefix + "/media/assets/{asset_id}")
def get_media_asset(asset_id: str):
    metadata, path = safe_asset_path(asset_id)

    media_type = mimetypes.guess_type(path.name)[0]

    if not media_type:
        media_type = "application/octet-stream"

    return FileResponse(
        path,
        media_type=media_type,
        filename=path.name,
        content_disposition_type="inline",
    )


# --------------------------------------------------
# Magpie voice
# --------------------------------------------------

@app.post(settings.api_prefix + "/voice/magpie")
def voice(payload: dict):
    text_value = str(payload.get("text", ""))

    if not text_value or len(text_value) > 5000:
        raise HTTPException(
            400,
            "Text must contain 1-5000 characters.",
        )

    try:
        return generate_magpie(
            text_value,
            str(payload.get("language", "ar-MSA")),
            str(payload.get("voice", "default")),
        )
    except Exception as exc:
        raise HTTPException(503, str(exc))


# --------------------------------------------------
# Render
# --------------------------------------------------

@app.post(settings.api_prefix + "/render")
def render(req: RenderRequest):
    try:
        return render_project(req)
    except Exception as exc:
        raise HTTPException(400, str(exc))


# --------------------------------------------------
# Generated files
# --------------------------------------------------

@app.get(settings.api_prefix + "/files/{filename}")
def get_output_file(filename: str):
    if Path(filename).name != filename or filename in {".", ".."}:
        raise HTTPException(400, "Invalid filename.")

    path = OUTPUTS / filename

    if not path.is_file():
        raise HTTPException(404, "File not found.")

    media_type = (
        "audio/wav"
        if filename.lower().endswith(".wav")
        else "video/mp4"
    )

    return FileResponse(
        path,
        media_type=media_type,
        filename=filename,
)
