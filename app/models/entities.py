"""Column schema for every Google Sheet tab. The spreadsheet is the database:
each tab is a table, each row a record, first row holds the headers.

`member_number` is the join key everywhere so the sheet stays human-readable
(no opaque numeric ids flying between tabs, admins can read it directly).
"""

TABS: dict[str, list[str]] = {
    "Members": [
        "id", "member_number", "name", "profession", "password_hash",
        "role", "profile_photo", "created_at",
    ],
    "Meetings": ["id", "name", "date", "created_at"],
    "Attendance": ["id", "meeting_id", "member_number", "present", "created_at"],
    "Referrals": [
        "id", "meeting_id", "from_member_number", "to_member_number",
        "note", "status", "closed_at", "created_at",
    ],
    "Requests": ["id", "member_number", "note", "status", "created_at"],
    "Sessions": ["token", "member_number", "created_at", "expires_at"],
    "Logins": [
        "id", "member_number", "ip", "isp", "city", "country", "device", "os",
        "browser", "screen_size", "timezone", "language", "user_agent", "created_at",
    ],
    "Activity": [
        "id", "member_number", "action", "detail", "ip", "device", "os",
        "browser", "created_at",
    ],
}

REFERRAL_STATUSES = ("open", "closed")

# Tabs keyed by token instead of numeric id.
TOKEN_KEYED = {"Sessions"}


def to_bool(value) -> bool:
    """Read a boolean from whatever an admin typed into the sheet."""
    if isinstance(value, bool):
        return value
    return str(value or "").strip().lower() in {"1", "true", "yes", "y", "present"}


def yesno(value: bool) -> str:
    return "yes" if value else "no"


def member_public(row: dict) -> dict:
    return {
        "id": row.get("id"),
        "name": row.get("name"),
        "profession": row.get("profession", ""),
        "member_number": row.get("member_number"),
        "profile_photo": row.get("profile_photo"),
        "role": row.get("role", "member"),
    }
