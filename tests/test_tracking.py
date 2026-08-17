from tests.conftest import auth

CLIENT_HEADERS = {
    "X-Client-Screen": "390x844",
    "X-Client-Timezone": "Asia/Kolkata",
    "X-Client-Language": "en-IN",
    "User-Agent": (
        "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
        "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 "
        "Mobile/15E148 Safari/604.1"
    ),
}


def test_failed_login_recorded(client, store):
    res = client.post(
        "/api/auth/login",
        json={"member_number": "BNI001", "password": "wrong"},
        headers=CLIENT_HEADERS,
    )
    assert res.status_code == 401
    failed = [r for r in store.read("Activity") if r.get("action") == "failed_login"]
    assert len(failed) == 1
    assert failed[0]["member_number"] == "BNI001"
    assert failed[0]["device"] == "mobile"
    assert failed[0]["browser"] == "Safari"
    assert failed[0]["ip"]


def test_failed_login_unknown_member_recorded(client, store):
    res = client.post("/api/auth/login", json={"member_number": "ZZZ", "password": "x"})
    assert res.status_code == 401
    failed = [r for r in store.read("Activity") if r.get("action") == "failed_login"]
    assert len(failed) == 1
    assert failed[0]["member_number"] == "ZZZ"


def test_logout_records_device(client, member_token, store):
    client.post("/api/auth/logout", headers={**auth(member_token), **CLIENT_HEADERS})
    logout_row = [r for r in store.read("Activity") if r.get("action") == "logout"]
    assert len(logout_row) == 1
    assert logout_row[0]["device"] == "mobile"
    assert logout_row[0]["os"] == "iOS"
    assert logout_row[0]["browser"] == "Safari"
    assert logout_row[0]["ip"]


def test_login_records_device_and_place(client, store):
    res = client.post(
        "/api/auth/login",
        json={"member_number": "BNI002", "password": "pass"},
        headers=CLIENT_HEADERS,
    )
    assert res.status_code == 200
    logins = store.read("Logins")
    assert len(logins) == 1
    row = logins[0]
    assert row["screen_size"] == "390x844"
    assert row["timezone"] == "Asia/Kolkata"
    assert row["language"] == "en-IN"
    assert row["device"] == "mobile"
    assert row["os"] == "iOS"
    assert row["browser"] == "Safari"


def test_action_logs_carry_device(client, member_token, store):
    client.post(
        "/api/referrals",
        headers={**auth(member_token), **CLIENT_HEADERS},
        json={"to_member_number": "BNI002", "note": "A lead."},
    )
    row = [r for r in store.read("Activity") if r.get("action") == "give_referral"][0]
    assert row["device"] == "mobile"
    assert row["browser"] == "Safari"


def test_analytics_counts_failed_logins(client, admin_token, store):
    client.post("/api/auth/login", json={"member_number": "BNI001", "password": "bad"})
    client.post("/api/auth/login", json={"member_number": "BNI001", "password": "bad"})
    analytics = client.get("/api/admin/analytics", headers=auth(admin_token)).json()
    assert analytics["failed_logins"] == 2
