import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import Attendance, Meeting, User
from app.services.errors import NotFoundError, ServiceError


def get_meeting(db: Session, meeting_id: int) -> Meeting:
    meeting = db.get(Meeting, meeting_id)
    if meeting is None:
        raise NotFoundError("Meeting not found.")
    return meeting


def list_meetings(db: Session) -> list[Meeting]:
    return list(db.scalars(select(Meeting).order_by(Meeting.date.desc(), Meeting.id.desc())))


def create_meeting(db: Session, *, name: str, date: datetime.date) -> Meeting:
    if not name.strip():
        raise ServiceError("Meeting name is required.")
    meeting = Meeting(name=name.strip(), date=date)
    db.add(meeting)
    db.commit()
    db.refresh(meeting)
    return meeting


def update_meeting(db: Session, meeting_id: int, *, name: str, date: datetime.date) -> Meeting:
    meeting = get_meeting(db, meeting_id)
    if name:
        meeting.name = name.strip()
    meeting.date = date
    db.commit()
    db.refresh(meeting)
    return meeting


def delete_meeting(db: Session, meeting_id: int) -> None:
    meeting = get_meeting(db, meeting_id)
    db.delete(meeting)
    db.commit()


def _existing_attendance(db: Session, meeting_id: int) -> dict[int, Attendance]:
    rows = db.scalars(select(Attendance).where(Attendance.meeting_id == meeting_id))
    return {row.user_id: row for row in rows}


def get_attendance(db: Session, meeting_id: int) -> list[dict]:
    """All members with their presence for a meeting (None = not marked yet)."""
    get_meeting(db, meeting_id)
    marked = _existing_attendance(db, meeting_id)
    members = db.scalars(select(User).order_by(User.name))
    return [
        {
            "member": member.public_dict(),
            "present": marked[member.id].present if member.id in marked else None,
        }
        for member in members
    ]


def mark_attendance(db: Session, meeting_id: int, entries: list[dict]) -> None:
    """Upsert attendance for a meeting. entries: [{user_id, present}]."""
    get_meeting(db, meeting_id)
    marked = _existing_attendance(db, meeting_id)
    for entry in entries:
        user_id, present = int(entry["user_id"]), bool(entry["present"])
        if db.get(User, user_id) is None:
            raise NotFoundError(f"Member {user_id} not found.")
        record = marked.get(user_id)
        if record is None:
            db.add(Attendance(meeting_id=meeting_id, user_id=user_id, present=present))
        else:
            record.present = present
    db.commit()


def latest_attendance_status(db: Session, user_id: int) -> dict | None:
    """The member's presence at the most recent meeting, if any exists."""
    meeting = db.scalar(select(Meeting).order_by(Meeting.date.desc(), Meeting.id.desc()).limit(1))
    if meeting is None:
        return None
    record = db.scalar(
        select(Attendance).where(Attendance.meeting_id == meeting.id, Attendance.user_id == user_id)
    )
    return {
        "meeting": meeting.public_dict(),
        "present": record.present if record is not None else None,
    }
