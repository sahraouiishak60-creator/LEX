import json, urllib.request
from pathlib import Path
from .config import settings
from .storage import OUTPUTS

def generate_magpie(text: str, language: str = "ar-MSA", voice: str = "default") -> dict:
    if not settings.magpie_url:
        raise RuntimeError("MAGPIE_URL is not configured. Voice generation is not active yet.")
    payload = {
        "model": "default", "input": text, "voice": voice,
        "language": language, "response_format": "wav"
    }
    headers = {"Content-Type": "application/json"}
    if settings.magpie_api_key:
        headers["Authorization"] = "Bearer " + settings.magpie_api_key
    req = urllib.request.Request(
        settings.magpie_url.rstrip("/") + "/v1/audio/speech",
        data=json.dumps(payload, ensure_ascii=False).encode(),
        headers=headers, method="POST"
    )
    with urllib.request.urlopen(req, timeout=600) as response:
        audio = response.read(30 * 1024 * 1024 + 1)
    if len(audio) < 44 or len(audio) > 30 * 1024 * 1024 or audio[:4] != b"RIFF":
        raise RuntimeError("Magpie endpoint did not return a valid WAV file.")
    name = "narration-" + __import__("uuid").uuid4().hex + ".wav"
    path = OUTPUTS / name
    path.write_bytes(audio)
    return {"filename": name, "path": str(path), "bytes": len(audio), "download_path": f"/api/v1/files/{name}"}
