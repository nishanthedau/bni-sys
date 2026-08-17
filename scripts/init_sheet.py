"""Create/verify the Google Sheet tabs for the portal.

Usage:
    uv run python scripts/init_sheet.py <sheet-id> [credentials.json]

Tabs are created only if missing; existing tabs are left untouched.
"""

import sys

from app.models.entities import TABS


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: uv run python scripts/init_sheet.py <sheet-id> [credentials.json]")
        sys.exit(1)

    sheet_id = sys.argv[1]
    credentials_path = sys.argv[2] if len(sys.argv) > 2 else "storage/credentials.json"

    import gspread
    from google.oauth2.service_account import Credentials

    scope = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive",
    ]
    creds = Credentials.from_service_account_file(credentials_path, scopes=scope)
    sh = gspread.authorize(creds).open_by_key(sheet_id)

    existing = {ws.title for ws in sh.worksheets()}
    for tab, columns in TABS.items():
        if tab in existing:
            print(f"  ok    {tab} (exists)")
        else:
            ws = sh.add_worksheet(title=tab, rows=1, cols=len(columns))
            ws.update("A1", [columns], value_input_option="USER_ENTERED")
            print(f"  added {tab}")

    print("Done. Make sure the sheet is shared with the service account email.")


if __name__ == "__main__":
    main()
