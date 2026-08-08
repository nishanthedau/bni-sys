import os

from app.services.spreadsheet_service import HEADERS, spreadsheet_path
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
    ids = [m["id"] for m in members]
    assert len(members) == 2  # Admin + Bob, Alice excluded
    assert 2 not in ids  # Alice (logged-in user) is not selectable


def test_give_referral_and_history(client, member_token):
    res = client.post(
        "/api/referrals",
        headers=auth(member_token),
        json={"to_user_id": 3, "note": "Needs a plumber."},
    )
    assert res.status_code == 200
    assert res.json()["referral"]["to_user"]["name"] == "Bob"

    dash = client.get("/api/dashboard", headers=auth(member_token)).json()
    assert dash["counts"]["given"] == 1
    assert dash["recent_referrals"][0]["note"] == "Needs a plumber."


def test_self_referral_rejected(client, member_token):
    res = client.post(
        "/api/referrals", headers=auth(member_token), json={"to_user_id": 2, "note": "nope"}
    )
    assert res.status_code == 400


def test_empty_note_rejected(client, member_token):
    res = client.post(
        "/api/referrals", headers=auth(member_token), json={"to_user_id": 3, "note": "   "}
    )
    assert res.status_code == 400


def test_referral_appended_to_spreadsheet(client, member_token):
    client.post(
        "/api/referrals",
        headers=auth(member_token),
        json={"to_user_id": 3, "note": "Sheet row."},
    )
    lines = spreadsheet_path().read_text(encoding="utf-8-sig").strip().splitlines()
    assert lines[0] == ",".join(HEADERS)
    assert "Sheet row." in lines[-1]
    assert os.path.exists(spreadsheet_path())


def test_referral_to_unknown_member(client, member_token):
    res = client.post(
        "/api/referrals", headers=auth(member_token), json={"to_user_id": 999, "note": "nope"}
    )
    assert res.status_code == 404


def test_received_count_updates(client, member_token, admin_token):
    client.post(
        "/api/referrals", headers=auth(admin_token), json={"to_user_id": 2, "note": "A lead."}
    )
    dash = client.get("/api/dashboard", headers=auth(member_token)).json()
    assert dash["counts"]["received"] == 1
