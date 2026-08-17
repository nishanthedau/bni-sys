"""In-memory backend for demo mode and tests. Data is lost on restart."""

from app.db.base import Backend


class MemoryBackend(Backend):
    def __init__(self):
        self._tables: dict[str, list[dict]] = {}

    def read(self, tab: str) -> list[dict]:
        return [dict(r) for r in self._tables.get(tab, [])]

    def write(self, tab: str, rows: list[dict]) -> None:
        self._tables[tab] = [dict(r) for r in rows]

    def has_table(self, tab: str) -> bool:
        return tab in self._tables

    def create_table(self, tab: str, columns: list[str]) -> None:
        self._tables[tab] = []
