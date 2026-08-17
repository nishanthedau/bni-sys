from functools import lru_cache

from app.core.config import get_settings
from app.db.base import Store
from app.db.memory import MemoryBackend
from app.db.sheets import SheetsBackend


@lru_cache
def get_store() -> Store:
    settings = get_settings()
    if settings.storage_backend == "sheets":
        return Store(SheetsBackend(settings.google_sheet_id, settings.google_credentials_path))
    return Store(MemoryBackend())
