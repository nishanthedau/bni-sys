import datetime

from app.db.base import Store
from app.models.entities import REFERRAL_STATUSES
from app.services import member_service
from app.services.errors import ForbiddenError, NotFoundError, ServiceError


def _member_index(store: Store) -> dict[str, dict]:
    return {
        m["member_number"]: member_service._public(m)
        for m in store.read("Members")
    }


def _meeting_index(store: Store) -> dict[str, dict]:
    return {
        str(m["id"]): {"id": m["id"], "name": m["name"], "date": m["date"]}
        for m in store.read("Meetings")
    }


def give_referral(store: Store, *, from_member_number: str, to_member_number: str, note: str) -> dict:
    from_number = str(from_member_number).strip().upper()
    to_number = str(to_member_number).strip().upper()
    if from_number == to_number:
        raise ServiceError("You can't give a referral to yourself.")
    if not note.strip():
        raise ServiceError("Please describe the referral so the member knows what to do with it.")
    if store.find_one("Members", member_number=to_number) is None:
        raise NotFoundError("That member no longer exists.")
    referral = store.add(
        "Referrals",
        {
            "from_member_number": from_number,
            "to_member_number": to_number,
            "note": note.strip(),
            "meeting_id": "",
            "status": "open",
            "closed_at": "",
            "created_at": datetime.datetime.now().isoformat(timespec="seconds"),
        },
    )
    return referral


def close_referral(store: Store, *, referral_id: int, member_number: str) -> dict:
    """The receiver marks a received referral as done. Only they can close it."""
    referral = store.find_one("Referrals", id=str(referral_id))
    if referral is None:
        raise NotFoundError("Referral not found.")
    if str(member_number).strip().upper() != referral.get("to_member_number"):
        raise ForbiddenError("Only the member who received the referral can close it.")
    if referral.get("status") == "closed":
        raise ServiceError("This referral is already closed.", code="already_closed")
    if referral.get("status") not in REFERRAL_STATUSES:
        raise ServiceError("This referral has an unknown status.", code="bad_status")
    updated = store.update(
        "Referrals",
        referral_id,
        {"status": "closed", "closed_at": datetime.datetime.now().isoformat(timespec="seconds")},
    )
    return updated or referral


def _fallback_user(member_number: str) -> dict:
    return {"name": member_number, "member_number": member_number}


def serialize(store: Store, referral: dict) -> dict:
    index = _member_index(store)
    meetings = _meeting_index(store)
    return {
        "id": referral.get("id"),
        "note": referral.get("note"),
        "status": referral.get("status", "open"),
        "closed_at": referral.get("closed_at", ""),
        "created_at": referral.get("created_at", ""),
        "meeting": meetings.get(str(referral.get("meeting_id") or "")) or None,
        "from_user": index.get(
            referral.get("from_member_number", ""), _fallback_user(referral.get("from_member_number", ""))
        ),
        "to_user": index.get(
            referral.get("to_member_number", ""), _fallback_user(referral.get("to_member_number", ""))
        ),
    }


def list_referrals_for_member(store: Store, member_number: str, limit: int = 50) -> list[dict]:
    number = str(member_number).strip().upper()
    rows = [
        r
        for r in store.read("Referrals")
        if r.get("from_member_number") == number or r.get("to_member_number") == number
    ]
    rows.sort(key=lambda r: str(r.get("created_at", "")), reverse=True)
    return [serialize(store, r) for r in rows[:limit]]


def list_all_referrals(store: Store, limit: int = 200) -> list[dict]:
    rows = store.read("Referrals")
    rows.sort(key=lambda r: str(r.get("created_at", "")), reverse=True)
    return [serialize(store, r) for r in rows[:limit]]


def referral_counts(store: Store, member_number: str) -> dict:
    number = str(member_number).strip().upper()
    rows = store.read("Referrals")
    received = [r for r in rows if r.get("to_member_number") == number]
    return {
        "given": sum(1 for r in rows if r.get("from_member_number") == number),
        "received": len(received),
        "received_open": sum(1 for r in received if r.get("status") != "closed"),
    }


def serialize_request(store: Store, request: dict) -> dict:
    index = _member_index(store)
    return {
        "id": request.get("id"),
        "note": request.get("note"),
        "status": request.get("status", "open"),
        "created_at": request.get("created_at", ""),
        "user": index.get(request.get("member_number", ""), _fallback_user(request.get("member_number", ""))),
    }


def create_request(store: Store, *, member_number: str, note: str) -> dict:
    if not note.strip():
        raise ServiceError("Describe what kind of referral you're looking for.")
    request = store.add(
        "Requests",
        {
            "member_number": str(member_number).strip().upper(),
            "note": note.strip(),
            "status": "open",
            "created_at": datetime.datetime.now().isoformat(timespec="seconds"),
        },
    )
    return request


def list_open_requests(store: Store, limit: int = 50) -> list[dict]:
    rows = [
        r
        for r in store.read("Requests")
        if r.get("status") == "open"
    ]
    rows.sort(key=lambda r: str(r.get("created_at", "")), reverse=True)
    return [serialize_request(store, r) for r in rows[:limit]]


def list_my_requests(store: Store, member_number: str, limit: int = 20) -> list[dict]:
    rows = [r for r in store.read("Requests") if r.get("member_number") == str(member_number).strip().upper()]
    rows.sort(key=lambda r: str(r.get("created_at", "")), reverse=True)
    return [serialize_request(store, r) for r in rows[:limit]]


def fulfill_request(store: Store, *, request_id: int, from_member_number: str, note: str) -> dict:
    """A member sends a referral to whoever posted the request, closing it."""
    request = store.find_one("Requests", id=str(request_id))
    if request is None:
        raise NotFoundError("Referral request not found.")
    if request.get("status") != "open":
        raise ServiceError("That request has already been fulfilled.")
    if request.get("member_number") == str(from_member_number).strip().upper():
        raise ServiceError("You can't fulfill your own request.")
    referral = give_referral(
        store, from_member_number=from_member_number, to_member_number=request["member_number"], note=note
    )
    store.update("Requests", request_id, {"status": "fulfilled"})
    return referral


def dashboard_stats(store: Store) -> dict:
    """Admin-facing statistics about members, meetings and referral activity."""
    members = store.read("Members")
    meetings = store.read("Meetings")
    referrals = store.read("Referrals")

    latest_meeting = None
    latest_attendance = None
    if meetings:
        latest_meeting = max(meetings, key=lambda m: (str(m.get("date", "")), str(m.get("id", ""))))
        present = sum(
            1
            for r in store.read("Attendance")
            if str(r.get("meeting_id", "")) == str(latest_meeting["id"]) and r.get("present") == "yes"
        )
        latest_attendance = {
            "meeting": {
                "id": latest_meeting["id"],
                "name": latest_meeting["name"],
                "date": latest_meeting["date"],
            },
            "present": present,
            "total": len(members),
        }

    counts: dict[str, int] = {}
    for r in referrals:
        key = r.get("from_member_number", "")
        counts[key] = counts.get(key, 0) + 1
    index = {m["member_number"]: m.get("name", m["member_number"]) for m in members}
    top_givers = [
        {"name": index.get(k, k), "count": v}
        for k, v in sorted(counts.items(), key=lambda x: -x[1])[:5]
    ]

    return {
        "total_members": len(members),
        "total_meetings": len(meetings),
        "total_referrals": len(referrals),
        "open_referrals": sum(1 for r in referrals if r.get("status") != "closed"),
        "latest_attendance": latest_attendance,
        "top_givers": top_givers,
    }
