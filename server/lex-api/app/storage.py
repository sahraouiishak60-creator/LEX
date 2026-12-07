import json, os, uuid
from pathlib import Path
from .config import settings

ROOT = Path(settings.data_dir)
ASSETS = ROOT / "assets"
PROJECTS = ROOT / "projects"
OUTPUTS = ROOT / "outputs"
for folder in (ASSETS, PROJECTS, OUTPUTS):
    folder.mkdir(parents=True, exist_ok=True)

def save_json(folder: Path, data: dict, name: str | None = None) -> str:
    item_id = name or str(uuid.uuid4())
    (folder / f"{item_id}.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return item_id

def read_json(folder: Path, item_id: str):
    path = folder / f"{item_id}.json"
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))

def list_json(folder: Path):
    result = []
    for path in folder.glob("*.json"):
        try:
            result.append(json.loads(path.read_text(encoding="utf-8")))
        except Exception:
            continue
    return result
