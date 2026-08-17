"""Store: a tiny table abstraction over a backend (memory or Google Sheets).

Tables are lists of dicts keyed by the schema headers in models.entities.TABS.
Numeric `id` columns auto-increment from the current max. This keeps services
identical regardless of whether the spreadsheet is real Google Sheets or an
in-memory stand-in for demo/tests.
"""

from abc import ABC, abstractmethod

from app.models.entities import TABS, TOKEN_KEYED


class Backend(ABC):
    @abstractmethod
    def read(self, tab: str) -> list[dict]:
        """All data rows for a tab (dicts keyed by header)."""

    @abstractmethod
    def write(self, tab: str, rows: list[dict]) -> None:
        """Replace all data rows for a tab."""

    @abstractmethod
    def has_table(self, tab: str) -> bool:
        ...

    @abstractmethod
    def create_table(self, tab: str, columns: list[str]) -> None:
        ...

    def ensure_columns(self, tab: str, columns: list[str]) -> None:
        """Add any missing headers to an existing table. No-op by default."""
        return


class Store:
    def __init__(self, backend: Backend):
        self._backend = backend
        for tab, columns in TABS.items():
            if not backend.has_table(tab):
                backend.create_table(tab, columns)
            else:
                backend.ensure_columns(tab, columns)

    def read(self, tab: str) -> list[dict]:
        return self._backend.read(tab)

    def replace(self, tab: str, rows: list[dict]) -> None:
        self._backend.write(tab, rows)

    def _next_id(self, rows: list[dict]) -> int:
        return (max((int(r["id"]) for r in rows if r.get("id")), default=0)) + 1

    def add(self, tab: str, fields: dict) -> dict:
        rows = self._backend.read(tab)
        row = dict(fields) if tab in TOKEN_KEYED else {"id": str(self._next_id(rows)), **fields}
        rows.append(row)
        self._backend.write(tab, rows)
        return dict(row)

    def update(self, tab: str, key, updates: dict) -> dict | None:
        rows = self._backend.read(tab)
        for i, row in enumerate(rows):
            if self._matches(row, tab, key):
                rows[i] = {**row, **updates}
                self._backend.write(tab, rows)
                return dict(rows[i])
        return None

    def delete(self, tab: str, key) -> bool:
        rows = self._backend.read(tab)
        kept = [r for r in rows if not self._matches(r, tab, key)]
        if len(kept) == len(rows):
            return False
        self._backend.write(tab, kept)
        return True

    def find(self, tab: str, **filters) -> list[dict]:
        return [r for r in self._backend.read(tab) if all(r.get(k) == v for k, v in filters.items())]

    def find_one(self, tab: str, **filters) -> dict | None:
        for r in self._backend.read(tab):
            if all(r.get(k) == v for k, v in filters.items()):
                return dict(r)
        return None

    def _matches(self, row: dict, tab: str, key) -> bool:
        if tab in TOKEN_KEYED:
            return row.get("token") == key
        return str(row.get("id", "")) == str(key)


def find_member(store: Store, member_number: str) -> dict | None:
    return store.find_one("Members", member_number=str(member_number).strip().upper())
