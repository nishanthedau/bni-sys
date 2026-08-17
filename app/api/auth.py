from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.api.deps import ClientCtx, CurrentUser, StoreDep
from app.api.schemas import LoginRequest
from app.services import auth_service

router = APIRouter(prefix="/api/auth", tags=["auth"])
bearer_scheme = HTTPBearer(auto_error=False)


@router.post("/login")
def login(payload: LoginRequest, store: StoreDep, ctx: ClientCtx):
    session = auth_service.login(store, payload.member_number, payload.password, ctx)
    return {"token": session["token"], "user": session["member"]}


@router.post("/logout")
def logout(
    store: StoreDep,
    ctx: ClientCtx,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
):
    if credentials is not None:
        auth_service.logout(store, credentials.credentials, ctx)
    return {"detail": "Signed out."}


@router.get("/me")
def me(current_user: CurrentUser):
    return current_user
