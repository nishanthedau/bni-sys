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


def test_me_requires_token(client):
    assert client.get("/api/auth/me").status_code == 401


def test_me_returns_profile(client, member_token):
    res = client.get("/api/auth/me", headers=auth(member_token))
    assert res.status_code == 200
    assert res.json()["member_number"] == "BNI001"


def test_logout_invalidates_token(client, member_token):
    assert client.post("/api/auth/logout", headers=auth(member_token)).status_code == 200
    assert client.get("/api/auth/me", headers=auth(member_token)).status_code == 401


def auth(token):
    return {"Authorization": f"Bearer {token}"}
