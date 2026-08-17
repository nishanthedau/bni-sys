import datetime
import secrets

import bcrypt

from app.core.config import get_settings
from app.db.base import Store
from app.services.errors import AuthError, ForbiddenError
from app.services.tracking_service import ClientContext, log_action, log_login

settings = get_settings()


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def _member_by_number(store: Store, member_number: str) -> dict | None:
    return store.find_one("Members", member_number=str(member_number).strip().upper())


def login(store: Store, identifier: str, password: str, ctx: ClientContext) -> dict:
    """Members sign in with their member number. Returns the session dict."""
    member = _member_by_number(store, identifier)
    if member is None or not verify_password(password, member.get("password_hash", "")):
        log_action(
            store,
            {"member_number": str(identifier).strip().upper()},
            "failed_login",
            "Bad member number or password",
            ctx,
        )
        raise AuthError("Invalid credentials. Please try again.", code="invalid_credentials")

    token = secrets.token_urlsafe(32)
    created_at = datetime.datetime.now()
    expires_at = created_at + datetime.timedelta(hours=settings.token_ttl_hours)
    session = store.add(
        "Sessions",
        {
            "token": token,
            "member_number": member["member_number"],
            "created_at": created_at.isoformat(timespec="seconds"),
            "expires_at": expires_at.isoformat(timespec="seconds"),
        },
    )
    log_login(store, member, ctx)
    log_action(store, member, "login", "Signed in", ctx)
    return {**session, "member": member}


def logout(store: Store, token_value: str, ctx: ClientContext | None = None) -> None:
    session = store.find_one("Sessions", token=token_value)
    if session is not None:
        member = _member_by_number(store, session["member_number"])
        if member:
            log_action(store, member, "logout", "Signed out", ctx)
        store.delete("Sessions", token_value)


def get_member_from_token(store: Store, token_value: str | None) -> dict:
    if not token_value:
        raise AuthError("You need to sign in first.", code="unauthorized")
    session = store.find_one("Sessions", token=token_value)
    if session is None:
        raise AuthError("Your session is no longer valid. Please sign in again.", code="unauthorized")
    expires = session.get("expires_at", "")
    if expires and expires < datetime.datetime.now().isoformat(timespec="seconds"):
        store.delete("Sessions", token_value)
        raise AuthError("Your session has expired. Please sign in again.", code="session_expired")
    member = _member_by_number(store, session["member_number"])
    if member is None:
        store.delete("Sessions", token_value)
        raise AuthError("Your account no longer exists. Please contact the admin.", code="unauthorized")
    return member


def ensure_admin(member: dict) -> None:
    if member.get("role") != "admin":
        raise ForbiddenError()
