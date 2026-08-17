from tests.conftest import auth


def test_login_success(client):
    res = client.post("/api/auth/login", json={"member_number": "BNI001", "password": "pass"})
    assert res.status_code == 200
    data = res.json()
    assert data["token"]
    assert data["user"]["name"] == "Alice"
    assert data["user"]["member_number"] == "BNI001"


def test_login_bad_password(client):
    res = client.post("/api/auth/login", json={"member_number": "BNI001", "password": "wrong"})
    assert res.status_code == 401


def test_login_unknown_member(client):
    res = client.post("/api/auth/login", json={"member_number": "XXX", "password": "pass"})
    assert res.status_code == 401


def test_login_case_insensitive(client):
    res = client.post("/api/auth/login", json={"member_number": "bni001", "password": "pass"})
    assert res.status_code == 200


def test_me_requires_token(client):
    assert client.get("/api/auth/me").status_code == 401


def test_me_returns_profile(client, member_token):
    res = client.get("/api/auth/me", headers=auth(member_token))
    assert res.status_code == 200
    assert res.json()["member_number"] == "BNI001"


def test_logout_invalidates_token(client, member_token):
    assert client.post("/api/auth/logout", headers=auth(member_token)).status_code == 200
    assert client.get("/api/auth/me", headers=auth(member_token)).status_code == 401


def test_login_recorded(client, store):
    res = client.post(
        "/api/auth/login",
        json={"member_number": "BNI001", "password": "pass"},
        headers={
            "X-Client-Screen": "390x844",
            "X-Client-Timezone": "Asia/Kolkata",
            "X-Client-Language": "en-IN",
        },
    )
    assert res.status_code == 200
    logins = store.read("Logins")
    assert len(logins) == 1
    assert logins[0]["member_number"] == "BNI001"
    assert logins[0]["screen_size"] == "390x844"
    assert logins[0]["timezone"] == "Asia/Kolkata"
    assert logins[0]["language"] == "en-IN"
    activity = store.read("Activity")
    assert activity[0]["action"] == "login"
