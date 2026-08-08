from tests.conftest import auth


def test_create_request(client, member_token):
    res = client.post(
        "/api/referral-requests",
        headers=auth(member_token),
        json={"note": "Looking for a mortgage broker."},
    )
    assert res.status_code == 200
    assert res.json()["request"]["status"] == "open"


def test_create_request_requires_note(client, member_token):
    res = client.post(
        "/api/referral-requests", headers=auth(member_token), json={"note": "   "}
    )
    assert res.status_code == 400


def test_open_requests_exclude_own(client, member_token, admin_token):
    client.post(
        "/api/referral-requests", headers=auth(member_token), json={"note": "Need a plumber."}
    )
    data = client.get("/api/referral-requests", headers=auth(member_token)).json()
    assert len(data["open_requests"]) == 0  # own request not shown to self
    assert data["my_requests"][0]["note"] == "Need a plumber."

    admin_view = client.get("/api/referral-requests", headers=auth(admin_token)).json()
    assert admin_view["open_requests"][0]["user"]["name"] == "Alice"


def test_fulfill_request_sends_referral(client, member_token, admin_token):
    req = client.post(
        "/api/referral-requests", headers=auth(member_token), json={"note": "Need a plumber."}
    ).json()["request"]

    res = client.post(
        f"/api/referral-requests/{req['id']}/fulfill",
        headers=auth(admin_token),
        json={"note": "Sending a lead."},
    )
    assert res.status_code == 200
    assert res.json()["referral"]["to_user"]["name"] == "Alice"

    # Referral counts reflect the fulfill action.
    dash = client.get("/api/dashboard", headers=auth(member_token)).json()
    assert dash["counts"]["received"] == 1

    # Request is now closed and can't be fulfilled twice.
    my_requests = client.get("/api/referral-requests", headers=auth(member_token)).json()["my_requests"]
    assert my_requests[0]["status"] == "fulfilled"

    again = client.post(
        f"/api/referral-requests/{req['id']}/fulfill",
        headers=auth(admin_token),
        json={"note": "second"},
    )
    assert again.status_code == 400


def test_cannot_fulfill_own_request(client, member_token):
    req = client.post(
        "/api/referral-requests", headers=auth(member_token), json={"note": "Need help."}
    ).json()["request"]
    res = client.post(
        f"/api/referral-requests/{req['id']}/fulfill",
        headers=auth(member_token),
        json={"note": "self"},
    )
    assert res.status_code == 400


def test_fulfill_unknown_request(client, admin_token):
    res = client.post(
        "/api/referral-requests/999/fulfill", headers=auth(admin_token), json={"note": "nope"}
    )
    assert res.status_code == 404
