from fastapi import APIRouter

from app.api.deps import ClientCtx, CurrentUser, StoreDep
from app.api.schemas import FulfillRequest, ReferralCreate, ReferralRequestCreate
from app.services import meeting_service, member_service, referral_service, tracking_service

router = APIRouter(prefix="/api", tags=["member"])


@router.get("/dashboard")
def dashboard(store: StoreDep, current_user: CurrentUser):
    return {
        "user": current_user,
        "attendance": meeting_service.latest_attendance_status(store, current_user["member_number"]),
        "counts": referral_service.referral_counts(store, current_user["member_number"]),
        "recent_referrals": referral_service.list_referrals_for_member(
            store, current_user["member_number"], limit=20
        ),
    }


@router.get("/members")
def members_for_referral_form(store: StoreDep, current_user: CurrentUser):
    """Members a user can hand a referral to (everyone except themselves)."""
    return [
        member_service._public(m)
        for m in member_service.list_members(store, exclude_member_number=current_user["member_number"])
    ]


@router.post("/referrals")
def give_referral(
    payload: ReferralCreate,
    store: StoreDep,
    current_user: CurrentUser,
    ctx: ClientCtx,
):
    referral = referral_service.give_referral(
        store,
        from_member_number=current_user["member_number"],
        to_member_number=payload.to_member_number,
        note=payload.note,
    )
    tracking_service.log_action(
        store, current_user, "give_referral", f"Referred to {payload.to_member_number}", ctx
    )
    to_member = member_service.get_member_by_number(store, payload.to_member_number)
    return {
        "detail": f"Referral given to {to_member['name']}.",
        "referral": referral_service.serialize(store, referral),
    }


@router.post("/referrals/{referral_id}/close")
def close_referral(
    referral_id: int,
    store: StoreDep,
    current_user: CurrentUser,
    ctx: ClientCtx,
):
    referral = referral_service.close_referral(
        store, referral_id=referral_id, member_number=current_user["member_number"]
    )
    tracking_service.log_action(
        store, current_user, "close_referral", f"Closed referral #{referral_id}", ctx
    )
    return {
        "detail": f"Referral #{referral['id']} marked as done.",
        "referral": referral_service.serialize(store, referral),
    }


@router.get("/referrals")
def my_referrals(store: StoreDep, current_user: CurrentUser):
    return referral_service.list_referrals_for_member(store, current_user["member_number"], limit=50)


@router.post("/referral-requests")
def create_request(
    payload: ReferralRequestCreate,
    store: StoreDep,
    current_user: CurrentUser,
    ctx: ClientCtx,
):
    request = referral_service.create_request(
        store, member_number=current_user["member_number"], note=payload.note
    )
    tracking_service.log_action(store, current_user, "post_request", request["note"], ctx)
    return {
        "detail": "Your referral request is posted.",
        "request": referral_service.serialize_request(store, request),
    }


@router.get("/referral-requests")
def list_requests(store: StoreDep, current_user: CurrentUser):
    """Open requests from other members plus the caller's own requests."""
    open_requests = [
        r
        for r in referral_service.list_open_requests(store)
        if r["user"]["member_number"] != current_user["member_number"]
    ]
    return {
        "open_requests": open_requests,
        "my_requests": referral_service.list_my_requests(store, current_user["member_number"]),
    }


@router.post("/referral-requests/{request_id}/fulfill")
def fulfill_request(
    request_id: int,
    payload: FulfillRequest,
    store: StoreDep,
    current_user: CurrentUser,
    ctx: ClientCtx,
):
    referral = referral_service.fulfill_request(
        store,
        request_id=request_id,
        from_member_number=current_user["member_number"],
        note=payload.note,
    )
    tracking_service.log_action(
        store, current_user, "fulfill_request", f"Closed request #{request_id}", ctx
    )
    to_member = member_service.get_member_by_number(store, referral["to_member_number"])
    return {
        "detail": f"Referral sent to {to_member['name']}.",
        "referral": referral_service.serialize(store, referral),
    }
