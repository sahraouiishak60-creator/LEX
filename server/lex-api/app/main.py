import uuid
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pathlib import Path
from .storage import OUTPUTS
from fastapi.middleware.cors import CORSMiddleware
from .config import settings
from .models import PlanRequest, RenderRequest
from .planner import create_plan
from .media import search_commons, download_asset
from .tts import generate_magpie
from .render import render_project

app = FastAPI(title=settings.app_name, version="0.1.0")
origins = [x.strip() for x in settings.cors_origins.split(",") if x.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins or ["*"], allow_credentials=False,
                   allow_methods=["GET","POST"], allow_headers=["*"])

@app.get("/health")
def health():
    return {"status": "ok", "service": "LEX Server", "version": "0.1.0"}

@app.post(settings.api_prefix + "/plan")
def plan(req: PlanRequest):
    try: return create_plan(req).model_dump()
    except Exception as exc: raise HTTPException(500, str(exc))

@app.get(settings.api_prefix + "/media/search")
def media_search(q: str, kind: str = "video", limit: int = 12):
    if not q.strip(): raise HTTPException(400, "Search query is required.")
    if kind not in {"video","image","audio"}: raise HTTPException(400, "Unsupported media kind.")
    try: return {"results": search_commons(q, kind, limit)}
    except Exception as exc: raise HTTPException(502, f"Media provider error: {exc}")

@app.post(settings.api_prefix + "/media/download")
def media_download(payload: dict):
    required = {"title","source_url","download_url","media_type"}
    if not required.issubset(payload): raise HTTPException(400, "Missing media metadata.")
    try: return download_asset(payload)
    except Exception as exc: raise HTTPException(502, f"Download failed: {exc}")

@app.post(settings.api_prefix + "/voice/magpie")
def voice(payload: dict):
    text = str(payload.get("text", ""))
    if not text or len(text) > 5000: raise HTTPException(400, "Text must contain 1-5000 characters.")
    try: return generate_magpie(text, str(payload.get("language","ar-MSA")), str(payload.get("voice","default")))
    except Exception as exc: raise HTTPException(503, str(exc))

@app.post(settings.api_prefix + "/render")
def render(req: RenderRequest):
    try: return render_project(req)
    except Exception as exc: raise HTTPException(400, str(exc))


@app.get(settings.api_prefix + "/files/{filename}")
def get_output_file(filename: str):
    # Only serve generated files from OUTPUTS; reject traversal and nested paths.
    if Path(filename).name != filename or filename in {".", ".."}:
        raise HTTPException(400, "Invalid filename.")
    path = OUTPUTS / filename
    if not path.is_file():
        raise HTTPException(404, "File not found.")
    media_type = "audio/wav" if filename.lower().endswith(".wav") else "video/mp4"
    return FileResponse(path, media_type=media_type, filename=filename)
