from typing import Literal
from pydantic import BaseModel, Field

class PlanRequest(BaseModel):
    prompt: str = Field(min_length=5, max_length=8000)
    language: Literal["ar", "en", "fr", "es"] = "ar"
    aspect_ratio: Literal["9:16", "16:9", "1:1"] = "9:16"
    target_seconds: int = Field(default=60, ge=5, le=1800)
    use_real_footage: bool = True
    allow_ai_generated_visuals: bool = False

class Scene(BaseModel):
    index: int
    duration_seconds: float
    visual_query: str
    narration: str = ""
    on_screen_text: str = ""

class EditPlan(BaseModel):
    title: str
    language: str
    aspect_ratio: str
    target_seconds: int
    narration_style: str
    music_mood: str
    subtitles: bool = True
    scenes: list[Scene]
    notes: list[str] = []

class AssetIn(BaseModel):
    title: str
    source_url: str
    download_url: str
    license: str = "unknown"
    author: str = "unknown"
    media_type: Literal["video", "image", "audio"]
    duration_seconds: float | None = None

class RenderRequest(BaseModel):
    project_id: str
    asset_ids: list[str] = Field(min_length=1, max_length=80)
    output_name: str = "lex-export.mp4"
    aspect_ratio: Literal["9:16", "16:9", "1:1"] = "9:16"
    narration_file: str | None = None
    music_file: str | None = None
    subtitles_file: str | None = None
    music_volume: float = Field(default=0.16, ge=0, le=1)
