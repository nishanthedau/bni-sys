from tests.conftest import auth


def test_admin_required(client, member_token):
    assert client.get("/api/admin/stats", headers=auth(member_token)).status_code == 403


def test_create_update_delete_member(client, admin_token):
    res = client.post(
        "/api/admin/members",
        headers=auth(admin_token),
        data={"name": "Carol", "member_number": "BNI003", "profession": "Photographer"},
    )
    assert res.status_code == 200
    member_id = res.json()["member"]["id"]

    updated = client.patch(
        f"/api/admin/members/{member_id}",
        headers=auth(admin_token),
        data={"profession": "Wedding Photographer"},
    )
    assert updated.status_code == 200
    assert updated.json()["member"]["profession"] == "Wedding Photographer"

    assert client.delete(f"/api/admin/members/{member_id}", headers=auth(admin_token)).status_code == 200
    remaining = client.get("/api/admin/members", headers=auth(admin_token)).json()
    assert all(m["id"] != member_id for m in remaining)


def test_duplicate_member_number(client, admin_token):
    res = client.post(
        "/api/admin/members",
        headers=auth(admin_token),
        data={"name": "Dup", "member_number": "BNI001"},
    )
    assert res.status_code == 400


def test_meeting_lifecycle(client, admin_token):
    created = client.post(
        "/api/admin/meetings", headers=auth(admin_token), json={"name": "Aug 20", "date": "2026-08-20"}
    )
    assert created.status_code == 200
    meeting_id = created.json()["meeting"]["id"]

    listed = client.get("/api/admin/meetings", headers=auth(admin_token)).json()
    assert any(m["id"] == meeting_id for m in listed)

    client.patch(
        f"/api/admin/meetings/{meeting_id}",
        headers=auth(admin_token),
        json={"name": "Aug 20 Evening", "date": "2026-08-20"},
    )
    client.delete(f"/api/admin/meetings/{meeting_id}", headers=auth(admin_token))
    remaining = client.get("/api/admin/meetings", headers=auth(admin_token)).json()
    assert all(m["id"] != meeting_id for m in remaining)


def test_mark_attendance(client, admin_token):
    meeting_id = client.get("/api/admin/meetings", headers=auth(admin_token)).json()[0]["id"]
    res = client.post(
        f"/api/admin/meetings/{meeting_id}/attendance",
        headers=auth(admin_token),
        json=[{"member_number": "BNI001", "present": True}, {"member_number": "BNI002", "present": False}],
    )
    assert res.status_code == 200

    rows = client.get(
        f"/api/admin/meetings/{meeting_id}/attendance", headers=auth(admin_token)
    ).json()["rows"]
    by_number = {row["member"]["member_number"]: row["present"] for row in rows}
    assert by_number["BNI001"] is True
    assert by_number["BNI002"] is False


def test_dashboard_stats(client, admin_token):
    stats = client.get("/api/admin/stats", headers=auth(admin_token)).json()
    assert stats["total_members"] == 3
    assert stats["total_meetings"] == 1
    assert stats["total_referrals"] == 0


def test_analytics_tracks_logins(client, admin_token):
    client.post("/api/auth/login", json={"member_number": "BNI002", "password": "pass"})
    client.post("/api/auth/login", json={"member_number": "BNI002", "password": "pass"})
    analytics = client.get("/api/admin/analytics", headers=auth(admin_token)).json()
    assert analytics["total_logins"] == 3  # admin_token login + two BNI002 logins
    assert analytics["unique_logins"] == 2
    assert [m["member_number"] for m in analytics["logins_by_member"]][0] == "BNI002"


def test_sessions_and_requests_endpoints(client, admin_token, member_token):
    sessions = client.get("/api/admin/sessions", headers=auth(admin_token)).json()
    assert any(s["member_number"] == "BNI001" for s in sessions)

    client.post(
        "/api/referral-requests", headers=auth(member_token), json={"note": "Need an auditor."}
    )
    requests = client.get("/api/admin/requests", headers=auth(admin_token)).json()
    assert any(r["note"] == "Need an auditor." for r in requests)

    activity = client.get("/api/admin/activity", headers=auth(admin_token)).json()
    assert any(a["action"] == "post_request" for a in activity)
