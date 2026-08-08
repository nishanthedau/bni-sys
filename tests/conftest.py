import datetime
import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.database import Base, get_db
from app.main import app
from app.models.entities import Meeting, Role, User
from app.services.auth_service import hash_password

_TEST_DIR = Path(tempfile.mkdtemp())
os.environ["REFERRAL_SPREADSHEET"] = str(_TEST_DIR / "referrals.csv")


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    with Session() as session:
        session.add(
            User(
                name="Admin",
                profession="Director",
                member_number="ADMIN1",
                password_hash=hash_password("adminpass"),
                role=Role.admin,
            )
        )
        session.add_all(
            [
                User(
                    name="Alice",
                    profession="Realtor",
                    member_number="BNI001",
                    password_hash=hash_password("pass"),
                ),
                User(
                    name="Bob",
                    profession="Plumber",
                    member_number="BNI002",
                    password_hash=hash_password("pass"),
                ),
            ]
        )
        session.add(Meeting(name="Weekly", date=datetime.date(2026, 8, 6)))
        session.commit()
        yield session

    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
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
