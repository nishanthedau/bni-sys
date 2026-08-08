import datetime
import secrets

import bcrypt
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.entities import AuthToken, Role, User
from app.services.errors import AuthError, ForbiddenError

settings = get_settings()


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def _issue_token(db: Session, user: User) -> AuthToken:
    token = secrets.token_urlsafe(32)
    expires_at = datetime.datetime.now() + datetime.timedelta(hours=settings.token_ttl_hours)
    record = AuthToken(user_id=user.id, token=token, expires_at=expires_at)
    db.add(record)
    db.commit()
    return record


def login(db: Session, identifier: str, password: str) -> AuthToken:
    """Members sign in with their member number. Returns a fresh auth token."""
    user = db.scalar(select(User).where(User.member_number == identifier))
    if user is None or not verify_password(password, user.password_hash):
        raise AuthError("Invalid credentials. Please try again.", code="invalid_credentials")
    return _issue_token(db, user)


def logout(db: Session, token_value: str) -> None:
    record = db.scalar(select(AuthToken).where(AuthToken.token == token_value))
    if record is not None:
        db.delete(record)
        db.commit()


def get_user_from_token(db: Session, token_value: str) -> User:
    if not token_value:
        raise AuthError("You need to sign in first.", code="unauthorized")
    record = db.scalar(select(AuthToken).where(AuthToken.token == token_value))
    if record is None:
        raise AuthError("Your session is no longer valid. Please sign in again.", code="unauthorized")
    if record.expires_at < datetime.datetime.now():
        db.delete(record)
        db.commit()
        raise AuthError("Your session has expired. Please sign in again.", code="session_expired")
    return record.user


def ensure_admin(user: User) -> None:
    if user.role != Role.admin:
        raise ForbiddenError()
