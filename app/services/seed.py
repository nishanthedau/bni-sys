"""Seed the store with demo data (used in memory/demo mode and by tests).

Idempotent: does nothing if Members already has rows.
"""

import datetime

from app.db.base import Store
from app.services import meeting_service, member_service, referral_service

DEMO_PASSWORD = "pass123"


def seed(store: Store) -> bool:
    if store.read("Members"):
        return False

    demo = [
        ("BNI001", "Aarav Mehta", "Chartered Accountant", "member"),
        ("BNI002", "Priya Sharma", "Mortgage Broker", "member"),
        ("BNI003", "Rajesh Iyer", "Interior Designer", "member"),
        ("BNI004", "Sunita Rao", "Insurance Advisor", "member"),
        ("ADMIN001", "Office Admin", "Chapter Admin", "admin"),
    ]
    for number, name, profession, role in demo:
        member_service.create_member(
            store,
            name=name,
            member_number=number,
            profession=profession,
            password=DEMO_PASSWORD if role == "member" else "admin123",
            role=role,
        )

    base = datetime.date(2026, 8, 1)
    meetings = []
    for i in range(3):
        date = base + datetime.timedelta(days=7 * i)
        meeting = meeting_service.create_meeting(store, name=f"Weekly meeting {i + 1}", date=date)
        meetings.append(meeting)

    members = [m for m in store.read("Members") if m["role"] == "member"]
    for meeting in meetings:
        entries = [{"member_number": m["member_number"], "present": True} for m in members]
        meeting_service.mark_attendance(store, int(meeting["id"]), entries)

    if len(members) >= 2:
        referral_service.give_referral(
            store,
            from_member_number=members[0]["member_number"],
            to_member_number=members[1]["member_number"],
            note="A property owner needs a home loan for their new project.",
        )
        referral_service.give_referral(
            store,
            from_member_number=members[1]["member_number"],
            to_member_number=members[0]["member_number"],
            note="Two restaurants that need accounts restructured.",
        )
        referral_service.create_request(
            store, member_number=members[2]["member_number"], note="Looking for an event photographer."
        )

    return True
