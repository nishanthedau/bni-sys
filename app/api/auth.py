from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.api.deps import CurrentUser, DbSession
from app.api.schemas import LoginRequest
from app.models.entities import AuthToken
from app.services import auth_service

router = APIRouter(prefix="/api/auth", tags=["auth"])
bearer_scheme = HTTPBearer(auto_error=False)


@router.post("/login")
def login(payload: LoginRequest, db: DbSession):
    token: AuthToken = auth_service.login(db, payload.member_number, payload.password)
    return {"token": token.token, "user": token.user.public_dict()}


@router.post("/logout")
def logout(
    db: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
):
    if credentials is not None:
        auth_service.logout(db, credentials.credentials)
    return {"detail": "Signed out."}


@router.get("/me")
def me(current_user: CurrentUser):
    return current_user.public_dict()
