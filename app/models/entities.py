import datetime
import enum

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class Role(enum.StrEnum):
    admin = "admin"
    member = "member"


class ReferralRequestStatus(enum.StrEnum):
    open = "open"
    fulfilled = "fulfilled"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    profession: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    member_number: Mapped[str] = mapped_column(String(20), nullable=False, unique=True, index=True)
    profile_photo: Mapped[str | None] = mapped_column(String(255), nullable=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[Role] = mapped_column(Enum(Role, native_enum=False), nullable=False, default=Role.member)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.now)

    tokens: Mapped[list["AuthToken"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    attendance: Mapped[list["Attendance"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    given_referrals: Mapped[list["Referral"]] = relationship(
        back_populates="from_user", foreign_keys="Referral.from_user_id", cascade="all, delete-orphan"
    )
    received_referrals: Mapped[list["Referral"]] = relationship(
        back_populates="to_user", foreign_keys="Referral.to_user_id"
    )
    referral_requests: Mapped[list["ReferralRequest"]] = relationship(back_populates="user")

    def public_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "profession": self.profession,
            "member_number": self.member_number,
            "profile_photo": self.profile_photo,
            "role": self.role.value,
        }


class AuthToken(Base):
    __tablename__ = "auth_tokens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    token: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.now)
    expires_at: Mapped[datetime.datetime] = mapped_column(DateTime, nullable=False)

    user: Mapped[User] = relationship(back_populates="tokens")


class Meeting(Base):
    __tablename__ = "meetings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    date: Mapped[datetime.date] = mapped_column(nullable=False, index=True)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.now)

    attendance: Mapped[list["Attendance"]] = relationship(
        back_populates="meeting", cascade="all, delete-orphan"
    )

    def public_dict(self) -> dict:
        return {"id": self.id, "name": self.name, "date": self.date.isoformat()}


class Attendance(Base):
    __tablename__ = "attendance"
    __table_args__ = (
        UniqueConstraint("meeting_id", "user_id", name="uq_meeting_user"),
        Index("ix_attendance_meeting", "meeting_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    meeting_id: Mapped[int] = mapped_column(ForeignKey("meetings.id"), nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    present: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.now)

    meeting: Mapped[Meeting] = relationship(back_populates="attendance")
    user: Mapped[User] = relationship(back_populates="attendance")


class Referral(Base):
    __tablename__ = "referrals"
    __table_args__ = (
        Index("ix_referrals_from", "from_user_id"),
        Index("ix_referrals_to", "to_user_id"),
        Index("ix_referrals_meeting", "meeting_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    meeting_id: Mapped[int | None] = mapped_column(ForeignKey("meetings.id"), nullable=True)
    from_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    to_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.now)

    meeting: Mapped[Meeting | None] = relationship()
    from_user: Mapped[User] = relationship(
        back_populates="given_referrals", foreign_keys=[from_user_id]
    )
    to_user: Mapped[User] = relationship(
        back_populates="received_referrals", foreign_keys=[to_user_id]
    )

    def public_dict(self) -> dict:
        return {
            "id": self.id,
            "meeting_id": self.meeting_id,
            "from_user": self.from_user.public_dict(),
            "to_user": self.to_user.public_dict(),
            "note": self.note,
            "created_at": self.created_at.isoformat(),
        }


class ReferralRequest(Base):
    __tablename__ = "referral_requests"
    __table_args__ = (Index("ix_requests_user", "user_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    note: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[ReferralRequestStatus] = mapped_column(
        Enum(ReferralRequestStatus, native_enum=False), nullable=False, default=ReferralRequestStatus.open
    )
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.now)

    user: Mapped[User] = relationship(back_populates="referral_requests")
