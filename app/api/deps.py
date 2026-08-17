from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.db import get_store
from app.db.base import Store
from app.services import auth_service, tracking_service

bearer_scheme = HTTPBearer(auto_error=False)

StoreDep = Annotated[Store, Depends(get_store)]


def get_current_user(
    store: StoreDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> dict:
    token = credentials.credentials if credentials else None
    return auth_service.get_member_from_token(store, token)


CurrentUser = Annotated[dict, Depends(get_current_user)]


def get_current_admin(current_user: CurrentUser) -> dict:
    auth_service.ensure_admin(current_user)
    return current_user


CurrentAdmin = Annotated[dict, Depends(get_current_admin)]


def get_client_context(request: Request) -> tracking_service.ClientContext:
    return tracking_service.build_client_context(request)


ClientCtx = Annotated[tracking_service.ClientContext, Depends(get_client_context)]
