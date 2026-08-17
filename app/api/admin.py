import uuid
from pathlib import Path

from fastapi import APIRouter, File, Form, UploadFile

from app.api.deps import CurrentAdmin, StoreDep
from app.api.schemas import AttendanceEntry, MeetingCreate, MeetingUpdate
from app.core.config import PHOTO_DIR
from app.services import meeting_service, member_service, referral_service, tracking_service
from app.services.errors import ServiceError

router = APIRouter(prefix="/api/admin", tags=["admin"])

_ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}


def _save_photo(upload: UploadFile) -> str:
    ext = Path(upload.filename or "").suffix.lower()
    if ext not in _ALLOWED_EXTENSIONS:
        raise ServiceError("Photo must be a JPG, PNG, WebP or GIF image.", code="bad_photo")
    PHOTO_DIR.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4().hex}{ext}"
    with open(PHOTO_DIR / filename, "wb") as out:
        while chunk := upload.file.read(1024 * 256):
            out.write(chunk)
    return filename


@router.get("/members")
def list_members(store: StoreDep, current_admin: CurrentAdmin):
    return [member_service._public(m) for m in member_service.list_members(store)]


@router.post("/members")
async def create_member(
    store: StoreDep,
    current_admin: CurrentAdmin,
    name: str = Form(...),
    member_number: str = Form(...),
    profession: str = Form(""),
    password: str = Form(""),
    profile_photo: UploadFile | None = File(None),
):
    photo = _save_photo(profile_photo) if profile_photo else None
    member = member_service.create_member(
        store,
        name=name,
        member_number=member_number,
        profession=profession,
        password=password,
        profile_photo=photo,
    )
    return {"detail": f"Member {member['name']} created.", "member": member_service._public(member)}


@router.patch("/members/{member_id}")
async def update_member(
    member_id: int,
    store: StoreDep,
    current_admin: CurrentAdmin,
    name: str | None = Form(None),
    member_number: str | None = Form(None),
    profession: str | None = Form(None),
    password: str | None = Form(None),
    profile_photo: UploadFile | None = File(None),
):
    updates = {
        "name": name,
        "member_number": member_number,
        "profession": profession,
        "password": password,
    }
    changed = {k: v for k, v in updates.items() if v is not None}
    member = member_service.update_member(store, member_id, **changed)
    if profile_photo:
        member = member_service.update_member(store, member_id, profile_photo=_save_photo(profile_photo))
    return {"detail": f"Member {member['name']} updated.", "member": member_service._public(member)}


@router.delete("/members/{member_id}")
def delete_member(member_id: int, store: StoreDep, current_admin: CurrentAdmin):
    member = member_service.get_member(store, member_id)
    member_service.delete_member(store, member_id)
    return {"detail": f"Member {member['name']} deleted."}


@router.get("/meetings")
def list_meetings(store: StoreDep, current_admin: CurrentAdmin):
    return [meeting_service._public(m) for m in meeting_service.list_meetings(store)]


@router.post("/meetings")
def create_meeting(payload: MeetingCreate, store: StoreDep, current_admin: CurrentAdmin):
    meeting = meeting_service.create_meeting(store, name=payload.name, date=payload.date)
    return {"detail": f"Meeting '{meeting['name']}' created.", "meeting": meeting_service._public(meeting)}


@router.patch("/meetings/{meeting_id}")
def update_meeting(
    meeting_id: int, payload: MeetingUpdate, store: StoreDep, current_admin: CurrentAdmin
):
    meeting = meeting_service.update_meeting(store, meeting_id, name=payload.name, date=payload.date)
    return {"detail": f"Meeting '{meeting['name']}' updated.", "meeting": meeting_service._public(meeting)}


@router.delete("/meetings/{meeting_id}")
def delete_meeting(meeting_id: int, store: StoreDep, current_admin: CurrentAdmin):
    meeting = meeting_service.get_meeting(store, meeting_id)
    meeting_service.delete_meeting(store, meeting_id)
    return {"detail": f"Meeting '{meeting['name']}' deleted."}


@router.get("/meetings/{meeting_id}/attendance")
def get_attendance(meeting_id: int, store: StoreDep, current_admin: CurrentAdmin):
    return {"rows": meeting_service.get_attendance(store, meeting_id)}


@router.post("/meetings/{meeting_id}/attendance")
def mark_attendance(
    meeting_id: int,
    payload: list[AttendanceEntry],
    store: StoreDep,
    current_admin: CurrentAdmin,
):
    meeting_service.mark_attendance(store, meeting_id, [e.model_dump() for e in payload])
    return {"detail": "Attendance saved."}


@router.get("/referrals")
def all_referrals(store: StoreDep, current_admin: CurrentAdmin):
    return referral_service.list_all_referrals(store)


@router.get("/stats")
def stats(store: StoreDep, current_admin: CurrentAdmin):
    return referral_service.dashboard_stats(store)


@router.get("/analytics")
def analytics(store: StoreDep, current_admin: CurrentAdmin):
    return tracking_service.analytics(store)


@router.get("/requests")
def all_requests(store: StoreDep, current_admin: CurrentAdmin):
    rows = store.read("Requests")
    rows.sort(key=lambda r: str(r.get("created_at", "")), reverse=True)
    return [referral_service.serialize_request(store, r) for r in rows]


@router.get("/logins")
def logins(store: StoreDep, current_admin: CurrentAdmin):
    members = {m["member_number"]: m.get("name", m["member_number"]) for m in store.read("Members")}
    rows = list(reversed(store.read("Logins")))
    for r in rows:
        r["name"] = members.get(r.get("member_number", ""), r.get("member_number", ""))
    return rows


@router.get("/activity")
def activity(store: StoreDep, current_admin: CurrentAdmin):
    members = {m["member_number"]: m.get("name", m["member_number"]) for m in store.read("Members")}
    rows = list(reversed(store.read("Activity")))
    for r in rows:
        r["name"] = members.get(r.get("member_number", ""), r.get("member_number", ""))
    return rows


@router.get("/sessions")
def sessions(store: StoreDep, current_admin: CurrentAdmin):
    members = {m["member_number"]: m.get("name", m["member_number"]) for m in store.read("Members")}
    rows = []
    for s in store.read("Sessions"):
        rows.append(
            {
                "token": s.get("token", "")[:12] + "…",
                "member_number": s.get("member_number", ""),
                "name": members.get(s.get("member_number", ""), s.get("member_number", "")),
                "created_at": s.get("created_at", ""),
                "expires_at": s.get("expires_at", ""),
            }
        )
    rows.sort(key=lambda r: r["created_at"], reverse=True)
    return rows
