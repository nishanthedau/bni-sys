import uuid
from pathlib import Path

from fastapi import APIRouter, File, Form, UploadFile

from app.api.deps import CurrentAdmin, DbSession
from app.api.schemas import AttendanceEntry, MeetingCreate, MeetingUpdate
from app.core.config import PHOTO_DIR
from app.services import meeting_service, member_service, referral_service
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
def list_members(db: DbSession, current_admin: CurrentAdmin):
    return [m.public_dict() for m in member_service.list_members(db)]


@router.post("/members")
async def create_member(
    db: DbSession,
    current_admin: CurrentAdmin,
    name: str = Form(...),
    member_number: str = Form(...),
    profession: str = Form(""),
    password: str = Form(""),
    profile_photo: UploadFile | None = File(None),
):
    photo = _save_photo(profile_photo) if profile_photo else None
    member = member_service.create_member(
        db, name=name, member_number=member_number, profession=profession,
        password=password, profile_photo=photo,
    )
    return {"detail": f"Member {member.name} created.", "member": member.public_dict()}


@router.patch("/members/{member_id}")
async def update_member(
    member_id: int,
    db: DbSession,
    current_admin: CurrentAdmin,
    name: str | None = Form(None),
    member_number: str | None = Form(None),
    profession: str | None = Form(None),
    password: str | None = Form(None),
    profile_photo: UploadFile | None = File(None),
):
    updates = {"name": name, "member_number": member_number, "profession": profession, "password": password}
    changed = {k: v for k, v in updates.items() if v is not None}
    member = member_service.update_member(db, member_id, **changed)
    if profile_photo:
        member.profile_photo = _save_photo(profile_photo)
        db.commit()
        db.refresh(member)
    return {"detail": f"Member {member.name} updated.", "member": member.public_dict()}


@router.delete("/members/{member_id}")
def delete_member(member_id: int, db: DbSession, current_admin: CurrentAdmin):
    member = member_service.get_member(db, member_id)
    member_service.delete_member(db, member_id)
    return {"detail": f"Member {member.name} deleted."}


@router.get("/meetings")
def list_meetings(db: DbSession, current_admin: CurrentAdmin):
    return [m.public_dict() for m in meeting_service.list_meetings(db)]


@router.post("/meetings")
def create_meeting(payload: MeetingCreate, db: DbSession, current_admin: CurrentAdmin):
    meeting = meeting_service.create_meeting(db, name=payload.name, date=payload.date)
    return {"detail": f"Meeting '{meeting.name}' created.", "meeting": meeting.public_dict()}


@router.patch("/meetings/{meeting_id}")
def update_meeting(meeting_id: int, payload: MeetingUpdate, db: DbSession, current_admin: CurrentAdmin):
    meeting = meeting_service.update_meeting(db, meeting_id, name=payload.name, date=payload.date)
    return {"detail": f"Meeting '{meeting.name}' updated.", "meeting": meeting.public_dict()}


@router.delete("/meetings/{meeting_id}")
def delete_meeting(meeting_id: int, db: DbSession, current_admin: CurrentAdmin):
    meeting = meeting_service.get_meeting(db, meeting_id)
    meeting_service.delete_meeting(db, meeting_id)
    return {"detail": f"Meeting '{meeting.name}' deleted."}


@router.get("/meetings/{meeting_id}/attendance")
def get_attendance(meeting_id: int, db: DbSession, current_admin: CurrentAdmin):
    return {"rows": meeting_service.get_attendance(db, meeting_id)}


@router.post("/meetings/{meeting_id}/attendance")
def mark_attendance(
    meeting_id: int,
    payload: list[AttendanceEntry],
    db: DbSession,
    current_admin: CurrentAdmin,
):
    meeting_service.mark_attendance(db, meeting_id, [e.model_dump() for e in payload])
    return {"detail": "Attendance saved."}


@router.get("/referrals")
def all_referrals(db: DbSession, current_admin: CurrentAdmin):
    return referral_service.list_all_referrals(db)


@router.get("/stats")
def stats(db: DbSession, current_admin: CurrentAdmin):
    return referral_service.dashboard_stats(db)
