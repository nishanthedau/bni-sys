from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import User
from app.services.auth_service import hash_password
from app.services.errors import NotFoundError, ServiceError


def get_member(db: Session, member_id: int) -> User:
    member = db.get(User, member_id)
    if member is None:
        raise NotFoundError("Member not found.")
    return member


def list_members(db: Session, exclude_user_id: int | None = None) -> list[User]:
    query = select(User).order_by(User.name)
    if exclude_user_id is not None:
        query = query.where(User.id != exclude_user_id)
    return list(db.scalars(query))


def create_member(
    db: Session,
    *,
    name: str,
    member_number: str,
    profession: str = "",
    password: str,
    profile_photo: str | None = None,
) -> User:
    member_number = member_number.strip().upper()
    if db.scalar(select(User).where(User.member_number == member_number)) is not None:
        raise ServiceError("That member number is already in use.", code="duplicate_member")
    if not name.strip():
        raise ServiceError("Name is required.")

    member = User(
        name=name.strip(),
        profession=profession.strip(),
        member_number=member_number,
        password_hash=hash_password(password or member_number),
        profile_photo=profile_photo,
    )
    db.add(member)
    db.commit()
    db.refresh(member)
    return member


def update_member(db: Session, member_id: int, *, name: str | None = None,
                  profession: str | None = None, member_number: str | None = None,
                  password: str | None = None) -> User:
    member = get_member(db, member_id)
    if name is not None:
        member.name = name.strip() or member.name
    if profession is not None:
        member.profession = profession.strip()
    if member_number is not None:
        new_number = member_number.strip().upper()
        taken = db.scalar(select(User).where(User.member_number == new_number, User.id != member_id))
        if taken is not None:
            raise ServiceError("That member number is already in use.", code="duplicate_member")
        member.member_number = new_number
    if password:
        member.password_hash = hash_password(password)
    db.commit()
    db.refresh(member)
    return member


def delete_member(db: Session, member_id: int) -> None:
    member = get_member(db, member_id)
    db.delete(member)
    db.commit()
