from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent
STORAGE_DIR = BASE_DIR / "storage"
PHOTO_DIR = STORAGE_DIR / "photos"
CREDENTIALS_DIR = STORAGE_DIR / "credentials.json"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "bni-referral-portal"
    app_env: str = "development"
    debug: bool = True
    secret_key: str = "change-me-in-production"

    # Storage: "memory" (demo, in-RAM) or "sheets" (Google Sheets).
    storage_backend: str = "memory"
    google_sheet_id: str = ""
    google_credentials_path: str = str(CREDENTIALS_DIR)

    ip_lookup_enabled: bool = True

    @property
    def token_ttl_hours(self) -> int:
        return 24 * 7


@lru_cache
def get_settings() -> Settings:
    return Settings()
