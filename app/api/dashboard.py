from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.api.schemas import FulfillRequest, ReferralCreate, ReferralRequestCreate
from app.models.entities import Referral
from app.services import meeting_service, member_service, referral_service

router = APIRouter(prefix="/api", tags=["member"])


@router.get("/dashboard")
def dashboard(db: DbSession, current_user: CurrentUser):
    return {
        "user": current_user.public_dict(),
        "attendance": meeting_service.latest_attendance_status(db, current_user.id),
        "counts": referral_service.referral_counts(db, current_user.id),
        "recent_referrals": referral_service.list_referrals_for_user(db, current_user.id, limit=20),
    }


@router.get("/members")
def members_for_referral_form(db: DbSession, current_user: CurrentUser):
    """Members a user can hand a referral to (everyone except themselves)."""
    return [m.public_dict() for m in member_service.list_members(db, exclude_user_id=current_user.id)]


@router.post("/referrals")
def give_referral(payload: ReferralCreate, db: DbSession, current_user: CurrentUser):
    referral: Referral = referral_service.give_referral(
        db, from_user_id=current_user.id, to_user_id=payload.to_user_id, note=payload.note
    )
    return {
        "detail": f"Referral given to {referral.to_user.name}.",
        "referral": referral_service.serialize(referral),
    }


@router.get("/referrals")
def my_referrals(db: DbSession, current_user: CurrentUser):
    return referral_service.list_referrals_for_user(db, current_user.id, limit=50)


@router.post("/referral-requests")
def create_request(payload: ReferralRequestCreate, db: DbSession, current_user: CurrentUser):
    request = referral_service.create_request(db, user_id=current_user.id, note=payload.note)
    return {
        "detail": "Your referral request is posted.",
        "request": referral_service.serialize_request(request),
    }


@router.get("/referral-requests")
def list_requests(db: DbSession, current_user: CurrentUser):
    """Open requests from other members plus the caller's own requests."""
    open_requests = [
        r
        for r in referral_service.list_open_requests(db)
        if r["user"]["id"] != current_user.id
    ]
    return {
        "open_requests": open_requests,
        "my_requests": referral_service.list_my_requests(db, current_user.id),
    }


@router.post("/referral-requests/{request_id}/fulfill")
def fulfill_request(request_id: int, payload: FulfillRequest, db: DbSession, current_user: CurrentUser):
    referral: Referral = referral_service.fulfill_request(
        db, request_id=request_id, from_user_id=current_user.id, note=payload.note
    )
    return {
        "detail": f"Referral sent to {referral.to_user.name}.",
        "referral": referral_service.serialize(referral),
    }
