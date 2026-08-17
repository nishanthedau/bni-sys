import datetime

import pytest
from fastapi.testclient import TestClient

from app.db import get_store
from app.db.base import Store
from app.db.memory import MemoryBackend
from app.main import app
from app.services import meeting_service, member_service


@pytest.fixture()
def store():
    store = Store(MemoryBackend())
    member_service.create_member(
        store, name="Admin", profession="Director", member_number="ADMIN1", password="adminpass", role="admin"
    )
    member_service.create_member(
        store, name="Alice", profession="Realtor", member_number="BNI001", password="pass"
    )
    member_service.create_member(
        store, name="Bob", profession="Plumber", member_number="BNI002", password="pass"
    )
    meeting_service.create_meeting(store, name="Weekly", date=datetime.date(2026, 8, 6))
    return store


@pytest.fixture()
def client(store):
    def override():
        return store

    app.dependency_overrides[get_store] = override
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def admin_token(client):
    res = client.post("/api/auth/login", json={"member_number": "ADMIN1", "password": "adminpass"})
    assert res.status_code == 200
    return res.json()["token"]


@pytest.fixture()
def member_token(client):
    res = client.post("/api/auth/login", json={"member_number": "BNI001", "password": "pass"})
    assert res.status_code == 200
    return res.json()["token"]


def auth(token):
    return {"Authorization": f"Bearer {token}"}
