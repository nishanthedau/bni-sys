from tests.conftest import auth


def test_dashboard_counts_and_attendance(client, member_token):
    res = client.get("/api/dashboard", headers=auth(member_token))
    assert res.status_code == 200
    data = res.json()
    assert data["user"]["name"] == "Alice"
    assert data["counts"]["given"] == 0
    assert data["counts"]["received"] == 0
    assert data["attendance"]["meeting"]["name"] == "Weekly"
    assert data["attendance"]["present"] is None


def test_members_excludes_self(client, member_token):
    members = client.get("/api/members", headers=auth(member_token)).json()
    numbers = [m["member_number"] for m in members]
    assert len(members) == 2  # Admin + Bob, Alice excluded
    assert "BNI001" not in numbers


def test_give_referral_and_history(client, member_token):
    res = client.post(
        "/api/referrals",
        headers=auth(member_token),
        json={"to_member_number": "BNI002", "note": "Needs a plumber."},
    )
    assert res.status_code == 200
    assert res.json()["referral"]["to_user"]["name"] == "Bob"

    dash = client.get("/api/dashboard", headers=auth(member_token)).json()
    assert dash["counts"]["given"] == 1
    assert dash["recent_referrals"][0]["note"] == "Needs a plumber."


def test_self_referral_rejected(client, member_token):
    res = client.post(
        "/api/referrals", headers=auth(member_token), json={"to_member_number": "BNI001", "note": "nope"}
    )
    assert res.status_code == 400


def test_empty_note_rejected(client, member_token):
    res = client.post(
        "/api/referrals", headers=auth(member_token), json={"to_member_number": "BNI002", "note": "   "}
    )
    assert res.status_code == 400


def test_referral_to_unknown_member(client, member_token):
    res = client.post(
        "/api/referrals", headers=auth(member_token), json={"to_member_number": "ZZZ999", "note": "nope"}
    )
    assert res.status_code == 404


def test_received_count_updates(client, member_token, admin_token):
    client.post(
        "/api/referrals", headers=auth(admin_token), json={"to_member_number": "BNI001", "note": "A lead."}
    )
    dash = client.get("/api/dashboard", headers=auth(member_token)).json()
    assert dash["counts"]["received"] == 1


def test_give_referral_logs_activity(client, member_token, store):
    client.post(
        "/api/referrals", headers=auth(member_token), json={"to_member_number": "BNI002", "note": "A lead."}
    )
    actions = [r["action"] for r in store.read("Activity")]
    assert "give_referral" in actions


def _give(client, token, to_number, note):
    return client.post(
        "/api/referrals", headers=auth(token), json={"to_member_number": to_number, "note": note}
    )


def test_referral_starts_open_and_counts_followup(client, member_token, admin_token):
    _give(client, admin_token, "BNI001", "Follow up on this.")
    dash = client.get("/api/dashboard", headers=auth(member_token)).json()
    assert dash["counts"]["received"] == 1
    assert dash["counts"]["received_open"] == 1

    ref = dash["recent_referrals"][0]
    assert ref["status"] == "open"
    assert ref["closed_at"] == ""


def test_receiver_can_close_referral(client, member_token, admin_token):
    _give(client, admin_token, "BNI001", "Home loan lead.")
    ref_id = client.get("/api/dashboard", headers=auth(member_token)).json()["recent_referrals"][0]["id"]

    res = client.post(f"/api/referrals/{ref_id}/close", headers=auth(member_token))
    assert res.status_code == 200
    closed = res.json()["referral"]
    assert closed["status"] == "closed"
    assert closed["closed_at"]

    dash = client.get("/api/dashboard", headers=auth(member_token)).json()
    assert dash["counts"]["received"] == 1
    assert dash["counts"]["received_open"] == 0


def test_only_receiver_can_close(client, member_token, admin_token):
    _give(client, member_token, "BNI002", "Plumber lead.")  # Bob receives it
    ref_id = client.get("/api/dashboard", headers=auth(member_token)).json()["recent_referrals"][0]["id"]

    # Sender (Alice) cannot close Bob's referral.
    res = client.post(f"/api/referrals/{ref_id}/close", headers=auth(member_token))
    assert res.status_code == 403

    # Admin (not the receiver) cannot close it either.
    res = client.post(f"/api/referrals/{ref_id}/close", headers=auth(admin_token))
    assert res.status_code == 403


def test_close_unknown_referral(client, member_token):
    res = client.post("/api/referrals/9999/close", headers=auth(member_token))
    assert res.status_code == 404


def test_cannot_close_twice(client, member_token, admin_token):
    _give(client, admin_token, "BNI001", "Once is enough.")
    ref_id = client.get("/api/dashboard", headers=auth(member_token)).json()["recent_referrals"][0]["id"]

    first = client.post(f"/api/referrals/{ref_id}/close", headers=auth(member_token))
    assert first.status_code == 200
    again = client.post(f"/api/referrals/{ref_id}/close", headers=auth(member_token))
    assert again.status_code == 400
    assert again.json()["code"] == "already_closed"


def test_close_requires_auth(client):
    res = client.post("/api/referrals/1/close")
    assert res.status_code == 401


def test_close_logs_activity(client, member_token, admin_token, store):
    _give(client, admin_token, "BNI001", "Lead for closing.")
    ref_id = client.get("/api/dashboard", headers=auth(member_token)).json()["recent_referrals"][0]["id"]
    client.post(f"/api/referrals/{ref_id}/close", headers=auth(member_token))
    actions = [r["action"] for r in store.read("Activity")]
    assert "close_referral" in actions
