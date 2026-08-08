"""Append every referral to a local CSV spreadsheet so members can open the
data in Excel / Google Sheets without touching the database."""

import csv
import os
from pathlib import Path

from app.core.config import STORAGE_DIR
from app.models.entities import Referral

HEADERS = [
    "id",
    "created_at",
    "from_name",
    "from_member_number",
    "to_name",
    "to_member_number",
    "note",
    "meeting",
]


def spreadsheet_path() -> Path:
    return Path(os.getenv("REFERRAL_SPREADSHEET", STORAGE_DIR / "referrals.csv"))


def _needs_header(handle) -> bool:
    return handle.tell() == 0


def append_referral(referral: Referral) -> None:
    path = spreadsheet_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=HEADERS)
        if _needs_header(handle):
            writer.writeheader()
        writer.writerow(
            {
                "id": referral.id,
                "created_at": referral.created_at.isoformat(),
                "from_name": referral.from_user.name,
                "from_member_number": referral.from_user.member_number,
                "to_name": referral.to_user.name,
                "to_member_number": referral.to_user.member_number,
                "note": referral.note or "",
                "meeting": referral.meeting.name if referral.meeting else "",
            }
        )
