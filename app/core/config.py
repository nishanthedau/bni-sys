from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent
STORAGE_DIR = BASE_DIR / "storage"
PHOTO_DIR = STORAGE_DIR / "photos"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "bni-referral-portal"
    app_env: str = "development"
    debug: bool = True
    secret_key: str = "change-me-in-production"

    db_host: str = "127.0.0.1"
    db_port: int = 3306
    db_name: str = "referral_portal"
    db_user: str = "root"
    db_password: str = ""

    @property
    def database_url(self) -> str:
        password = f":{self.db_password}" if self.db_password else ""
        return f"mysql+pymysql://{self.db_user}{password}@{self.db_host}:{self.db_port}/{self.db_name}?charset=utf8mb4"

    @property
    def token_ttl_hours(self) -> int:
        return 24 * 7


@lru_cache
def get_settings() -> Settings:
    return Settings()
