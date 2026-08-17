import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class LoginRequest(BaseModel):
    member_number: str = Field(min_length=1, max_length=20)
    password: str = Field(min_length=1, max_length=128)


class LoginResponse(BaseModel):
    token: str
    user: dict


class MemberCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    member_number: str = Field(min_length=1, max_length=20)
    profession: str = Field(default="", max_length=120)
    password: str = Field(default="", max_length=128)
    profile_photo: str | None = None

    @field_validator("member_number")
    @classmethod
    def normalize_number(cls, value: str) -> str:
        return value.strip().upper()


class MemberUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=100)
    member_number: str | None = Field(default=None, max_length=20)
    profession: str | None = Field(default=None, max_length=120)
    password: str | None = Field(default=None, max_length=128)

    @field_validator("member_number")
    @classmethod
    def normalize_number(cls, value: str | None) -> str | None:
        return value.strip().upper() if value else None


class MeetingCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    date: datetime.date


class MeetingUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=120)
    date: datetime.date | None = None


class AttendanceEntry(BaseModel):
    member_number: str = Field(min_length=1, max_length=20)
    present: bool


class ReferralCreate(BaseModel):
    to_member_number: str = Field(min_length=1, max_length=20)
    note: str = Field(min_length=1, max_length=1000)

    @field_validator("to_member_number")
    @classmethod
    def normalize_number(cls, value: str) -> str:
        return value.strip().upper()


class ReferralRequestCreate(BaseModel):
    note: str = Field(min_length=1, max_length=1000)


class FulfillRequest(BaseModel):
    note: str = Field(min_length=1, max_length=1000)


class ModelResponse(BaseModel):
    model_config = ConfigDict(extra="allow")
    detail: str | None = None
