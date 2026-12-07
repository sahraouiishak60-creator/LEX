import os
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "LEX Server"
    api_prefix: str = "/api/v1"
    data_dir: str = "/data"
    max_upload_mb: int = 500
    max_prompt_chars: int = 8000
    ffmpeg_bin: str = "ffmpeg"
    ffprobe_bin: str = "ffprobe"
    ollama_url: str = ""
    ollama_model: str = ""
    magpie_url: str = ""
    magpie_api_key: str = ""
    cors_origins: str = "*"
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
