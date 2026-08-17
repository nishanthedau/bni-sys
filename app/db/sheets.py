"""Google Sheets backend: the spreadsheet IS the database.

Requires a service account (see scripts/setup_google.md). The sheet must be
shared with the service account's email address.
"""

from app.db.base import Backend
from app.services.errors import ServiceError


class SheetsBackend(Backend):
    def __init__(self, sheet_id: str, credentials_path: str):
        try:
            import gspread
            from google.oauth2.service_account import Credentials
        except ImportError as exc:  # pragma: no cover
            raise ServiceError("gspread is not installed.") from exc

        scope = [
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive",
        ]
        try:
            creds = Credentials.from_service_account_file(credentials_path, scopes=scope)
            self._sh = gspread.authorize(creds).open_by_key(sheet_id)
        except FileNotFoundError as exc:
            raise ServiceError(
                f"Google credentials not found at {credentials_path}. "
                "Follow scripts/setup_google.md to set them up."
            ) from exc
        except Exception as exc:
            raise ServiceError(f"Could not open the Google Sheet: {exc}") from exc

    def _worksheet(self, tab: str):
        return self._sh.worksheet(tab)

    def read(self, tab: str) -> list[dict]:
        records = self._worksheet(tab).get_all_records()
        return [dict(r) for r in records]

    def write(self, tab: str, rows: list[dict]) -> None:
        ws = self._worksheet(tab)
        columns = ws.get("A1:1", value_render_option="UNFORMATTED_VALUE") or [[""]]
        headers = columns[0]
        values = [[str(r.get(h, "")) for h in headers] for r in rows]
        ws.clear()
        if values:
            ws.update("A1", [headers, *values], value_input_option="USER_ENTERED")
        else:
            ws.update("A1", [headers], value_input_option="USER_ENTERED")

    def has_table(self, tab: str) -> bool:
        try:
            self._worksheet(tab)
            return True
        except Exception:
            return False

    def create_table(self, tab: str, columns: list[str]) -> None:
        ws = self._sh.add_worksheet(title=tab, rows=1, cols=len(columns))
        ws.update("A1", [columns], value_input_option="USER_ENTERED")

    def ensure_columns(self, tab: str, columns: list[str]) -> None:
        """Append schema columns that are missing from an existing sheet tab."""
        ws = self._worksheet(tab)
        headers = (ws.get("A1:1", value_render_option="UNFORMATTED_VALUE") or [[""]])[0]
        missing = [c for c in columns if c not in headers]
        if missing:
            start = _col_letter(len(headers) + 1)
            ws.update(f"{start}1", [missing], value_input_option="USER_ENTERED")


def _col_letter(index: int) -> str:
    result = ""
    while index > 0:
        index, remainder = divmod(index - 1, 26)
        result = chr(ord("A") + remainder) + result
    return result
