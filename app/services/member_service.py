import datetime

from app.db.base import Store
from app.services.auth_service import hash_password
from app.services.errors import NotFoundError, ServiceError


def _public(member: dict) -> dict:
    return {
        "id": member.get("id"),
        "member_number": member.get("member_number"),
        "name": member.get("name"),
        "profession": member.get("profession", ""),
        "profile_photo": member.get("profile_photo", ""),
        "role": member.get("role", "member"),
    }


def get_member(store: Store, member_id: int) -> dict:
    member = store.find_one("Members", id=str(member_id))
    if member is None:
        raise NotFoundError("Member not found.")
    return member


def get_member_by_number(store: Store, member_number: str) -> dict:
    member = store.find_one("Members", member_number=str(member_number).strip().upper())
    if member is None:
        raise NotFoundError("Member not found.")
    return member


def list_members(store: Store, exclude_member_number: str | None = None) -> list[dict]:
    members = store.read("Members")
    members = sorted(members, key=lambda m: str(m.get("name", "")).lower())
    if exclude_member_number is not None:
        members = [m for m in members if m.get("member_number") != exclude_member_number]
    return members


def create_member(
    store: Store,
    *,
    name: str,
    member_number: str,
    profession: str = "",
    password: str,
    profile_photo: str | None = None,
    role: str = "member",
) -> dict:
    member_number = member_number.strip().upper()
    if store.find_one("Members", member_number=member_number) is not None:
        raise ServiceError("That member number is already in use.", code="duplicate_member")
    if not name.strip():
        raise ServiceError("Name is required.")

    member = store.add(
        "Members",
        {
            "member_number": member_number,
            "name": name.strip(),
            "profession": profession.strip(),
            "password_hash": hash_password(password or member_number),
            "profile_photo": profile_photo or "",
            "role": role,
            "created_at": datetime.datetime.now().isoformat(timespec="seconds"),
        },
    )
    return member


def update_member(
    store: Store,
    member_id: int,
    *,
    name: str | None = None,
    profession: str | None = None,
    member_number: str | None = None,
    password: str | None = None,
    profile_photo: str | None = None,
    role: str | None = None,
) -> dict:
    member = get_member(store, member_id)
    updates: dict = {}
    if name is not None:
        updates["name"] = name.strip() or member.get("name", "")
    if profession is not None:
        updates["profession"] = profession.strip()
    if member_number is not None:
        new_number = member_number.strip().upper()
        taken = store.find_one("Members", member_number=new_number)
        if taken is not None and str(taken.get("id")) != str(member_id):
            raise ServiceError("That member number is already in use.", code="duplicate_member")
        updates["member_number"] = new_number
    if password:
        updates["password_hash"] = hash_password(password)
    if profile_photo is not None:
        updates["profile_photo"] = profile_photo
    if role is not None:
        updates["role"] = role
    updated = store.update("Members", member_id, updates)
    return updated or member


def delete_member(store: Store, member_id: int) -> None:
    get_member(store, member_id)
    store.delete("Members", member_id)
