import datetime

from app.db.base import Store
from app.services.errors import NotFoundError, ServiceError


def _public(meeting: dict) -> dict:
    return {
        "id": meeting.get("id"),
        "name": meeting.get("name"),
        "date": meeting.get("date"),
    }


def get_meeting(store: Store, meeting_id: int) -> dict:
    meeting = store.find_one("Meetings", id=str(meeting_id))
    if meeting is None:
        raise NotFoundError("Meeting not found.")
    return meeting


def list_meetings(store: Store) -> list[dict]:
    meetings = store.read("Meetings")
    return sorted(meetings, key=lambda m: (str(m.get("date", "")), str(m.get("id", ""))), reverse=True)


def create_meeting(store: Store, *, name: str, date: datetime.date) -> dict:
    if not name.strip():
        raise ServiceError("Meeting name is required.")
    meeting = store.add(
        "Meetings",
        {
            "name": name.strip(),
            "date": date.isoformat(),
            "created_at": datetime.datetime.now().isoformat(timespec="seconds"),
        },
    )
    return meeting


def update_meeting(store: Store, meeting_id: int, *, name: str, date: datetime.date) -> dict:
    meeting = get_meeting(store, meeting_id)
    updates: dict = {}
    if name:
        updates["name"] = name.strip()
    updates["date"] = date.isoformat()
    updated = store.update("Meetings", meeting_id, updates)
    return updated or meeting


def delete_meeting(store: Store, meeting_id: int) -> None:
    get_meeting(store, meeting_id)
    store.delete("Meetings", meeting_id)


def _marked(store: Store, meeting_id: int) -> dict[str, bool]:
    return {
        r["member_number"]: r.get("present") == "yes"
        for r in store.read("Attendance")
        if str(r.get("meeting_id", "")) == str(meeting_id)
    }


def get_attendance(store: Store, meeting_id: int) -> list[dict]:
    """All members with their presence for a meeting (None = not marked yet)."""
    get_meeting(store, meeting_id)
    marked = _marked(store, meeting_id)
    members = list_members_sorted(store)
    return [
        {
            "member": _member_public(m),
            "present": marked.get(m["member_number"]) if m["member_number"] in marked else None,
        }
        for m in members
    ]


def _member_public(member: dict) -> dict:
    return {
        "id": member.get("id"),
        "member_number": member.get("member_number"),
        "name": member.get("name"),
        "profession": member.get("profession", ""),
    }


def list_members_sorted(store: Store) -> list[dict]:
    return sorted(store.read("Members"), key=lambda m: str(m.get("name", "")).lower())


def mark_attendance(store: Store, meeting_id: int, entries: list[dict]) -> None:
    """Upsert attendance for a meeting. entries: [{member_number, present}]."""
    get_meeting(store, meeting_id)
    existing = store.read("Attendance")
    by_key = {
        (r["meeting_id"], r["member_number"]): r
        for r in existing
        if str(r.get("meeting_id", "")) == str(meeting_id)
    }
    for entry in entries:
        number = str(entry["member_number"]).strip().upper()
        present = bool(entry["present"])
        if store.find_one("Members", member_number=number) is None:
            raise NotFoundError(f"Member {number} not found.")
        key = (str(meeting_id), number)
        if key in by_key:
            by_key[key]["present"] = "yes" if present else "no"
        else:
            existing.append(
                {
                    "id": str((max((int(r.get("id", 0)) for r in existing), default=0)) + 1),
                    "meeting_id": str(meeting_id),
                    "member_number": number,
                    "present": "yes" if present else "no",
                    "created_at": datetime.datetime.now().isoformat(timespec="seconds"),
                }
            )
    store.replace("Attendance", existing)


def latest_attendance_status(store: Store, member_number: str) -> dict | None:
    """The member's presence at the most recent meeting, if any exists."""
    meetings = list_meetings(store)
    if not meetings:
        return None
    meeting = meetings[0]
    record = store.find_one(
        "Attendance",
        meeting_id=str(meeting["id"]),
        member_number=str(member_number).strip().upper(),
    )
    return {
        "meeting": _public(meeting),
        "present": (record.get("present") == "yes") if record else None,
    }
