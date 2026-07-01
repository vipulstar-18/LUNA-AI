from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    """Runtime settings for LUNA."""

    model_config = SettingsConfigDict(env_file=".env", env_prefix="LUNA_")

    assistant_name: str = Field(default="LUNA")
    wake_word: str = Field(default="LUNA")
    environment: str = Field(default="development")
    database_path: Path = Field(default=ROOT_DIR / "data" / "luna.sqlite3")
    audit_retention_days: int = Field(default=365, ge=1)
    local_api_key: str | None = Field(default=None)
    ollama_base_url: str = Field(default="http://127.0.0.1:11434")
    ollama_model: str = Field(default="llama3.1")
    memory_backend: str = Field(default="sqlite")
    voice_stt_backend: str = Field(default="disabled")
    voice_tts_backend: str = Field(default="native")
    dashboard_enabled: bool = Field(default=True)
    allow_network_tools: bool = Field(default=False)


@lru_cache
def get_settings() -> Settings:
    return Settings()
