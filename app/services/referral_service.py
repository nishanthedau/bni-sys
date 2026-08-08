from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.entities import (
    Attendance,
    Meeting,
    Referral,
    ReferralRequest,
    ReferralRequestStatus,
    User,
)
from app.services.errors import NotFoundError, ServiceError
from app.services.spreadsheet_service import append_referral

logger = get_logger("referrals")


def give_referral(db: Session, *, from_user_id: int, to_user_id: int, note: str) -> Referral:
    if from_user_id == to_user_id:
        raise ServiceError("You can't give a referral to yourself.")
    if not note.strip():
        raise ServiceError("Please describe the referral so the member knows what to do with it.")
    if db.get(User, to_user_id) is None:
        raise NotFoundError("That member no longer exists.")
    referral = Referral(from_user_id=from_user_id, to_user_id=to_user_id, note=note.strip())
    db.add(referral)
    db.commit()
    db.refresh(referral)
    try:
        append_referral(referral)
    except OSError:
        # Spreadsheet is a convenience mirror; a write failure must not
        # break the referral itself.
        logger.exception("Could not append referral %s to spreadsheet", referral.id)
    return referral


def serialize(referral: Referral) -> dict:
    return {
        "id": referral.id,
        "note": referral.note,
        "created_at": referral.created_at.isoformat(),
        "meeting": referral.meeting.public_dict() if referral.meeting else None,
        "from_user": referral.from_user.public_dict(),
        "to_user": referral.to_user.public_dict(),
    }


def list_referrals_for_user(db: Session, user_id: int, limit: int = 50) -> list[dict]:
    rows = db.scalars(
        select(Referral)
        .where((Referral.from_user_id == user_id) | (Referral.to_user_id == user_id))
        .order_by(Referral.created_at.desc())
        .limit(limit)
    )
    return [serialize(r) for r in rows]


def list_all_referrals(db: Session, limit: int = 200) -> list[dict]:
    rows = db.scalars(select(Referral).order_by(Referral.created_at.desc()).limit(limit))
    return [serialize(r) for r in rows]


def referral_counts(db: Session, user_id: int) -> dict:
    given = db.scalar(
        select(func.count(Referral.id)).where(Referral.from_user_id == user_id)
    )
    received = db.scalar(
        select(func.count(Referral.id)).where(Referral.to_user_id == user_id)
    )
    return {"given": given or 0, "received": received or 0}


def serialize_request(request: ReferralRequest) -> dict:
    return {
        "id": request.id,
        "note": request.note,
        "status": request.status.value,
        "created_at": request.created_at.isoformat(),
        "user": request.user.public_dict(),
    }


def create_request(db: Session, *, user_id: int, note: str) -> ReferralRequest:
    if not note.strip():
        raise ServiceError("Describe what kind of referral you're looking for.")
    request = ReferralRequest(user_id=user_id, note=note.strip())
    db.add(request)
    db.commit()
    db.refresh(request)
    return request


def list_open_requests(db: Session, limit: int = 50) -> list[dict]:
    rows = db.scalars(
        select(ReferralRequest)
        .where(ReferralRequest.status == ReferralRequestStatus.open)
        .order_by(ReferralRequest.created_at.desc())
        .limit(limit)
    )
    return [serialize_request(r) for r in rows]


def list_my_requests(db: Session, user_id: int, limit: int = 20) -> list[dict]:
    rows = db.scalars(
        select(ReferralRequest)
        .where(ReferralRequest.user_id == user_id)
        .order_by(ReferralRequest.created_at.desc())
        .limit(limit)
    )
    return [serialize_request(r) for r in rows]


def fulfill_request(db: Session, *, request_id: int, from_user_id: int, note: str) -> Referral:
    """A member sends a referral to whoever posted the request, closing it."""
    request = db.get(ReferralRequest, request_id)
    if request is None:
        raise NotFoundError("Referral request not found.")
    if request.status != ReferralRequestStatus.open:
        raise ServiceError("That request has already been fulfilled.")
    if request.user_id == from_user_id:
        raise ServiceError("You can't fulfill your own request.")
    referral = give_referral(db, from_user_id=from_user_id, to_user_id=request.user_id, note=note)
    request.status = ReferralRequestStatus.fulfilled
    db.commit()
    return referral


def dashboard_stats(db: Session) -> dict:
    """Admin-facing statistics about members, meetings and referral activity."""
    total_members = db.scalar(select(func.count(User.id)))
    total_meetings = db.scalar(select(func.count(Meeting.id)))
    total_referrals = db.scalar(select(func.count(Referral.id)))

    latest_meeting = db.scalar(select(Meeting).order_by(Meeting.date.desc()).limit(1))
    latest_attendance = None
    if latest_meeting is not None:
        present = db.scalar(
            select(func.count(Attendance.id)).where(
                Attendance.meeting_id == latest_meeting.id, Attendance.present.is_(True)
            )
        )
        latest_attendance = {
            "meeting": latest_meeting.public_dict(),
            "present": present or 0,
            "total": total_members or 0,
        }

    top_givers = db.execute(
        select(User.name, func.count(Referral.id).label("count"))
        .join(Referral, Referral.from_user_id == User.id)
        .group_by(User.id)
        .order_by(func.count(Referral.id).desc())
        .limit(5)
    ).all()

    return {
        "total_members": total_members or 0,
        "total_meetings": total_meetings or 0,
        "total_referrals": total_referrals or 0,
        "latest_attendance": latest_attendance,
        "top_givers": [{"name": name, "count": count} for name, count in top_givers],
    }
