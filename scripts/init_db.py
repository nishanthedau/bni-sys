"""Create the MySQL database, tables, and seed demo data.

Usage:
    uv run python scripts/init_db.py
    uv run python scripts/init_db.py --seed-only
"""

import argparse
import datetime
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pymysql
from sqlalchemy import select

from app.core.config import get_settings
from app.db.database import Base, SessionLocal, engine
from app.models.entities import Attendance, Meeting, Referral, Role, User
from app.services.auth_service import hash_password
from app.services.member_service import create_member

SETTINGS = get_settings()


def create_database() -> None:
    conn = pymysql.connect(
        host=SETTINGS.db_host,
        port=SETTINGS.db_port,
        user=SETTINGS.db_user,
        password=SETTINGS.db_password,
        charset="utf8mb4",
    )
    try:
        with conn.cursor() as cur:
            create_sql = (
                f"CREATE DATABASE IF NOT EXISTS {SETTINGS.db_name} "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
            cur.execute(create_sql)
        conn.commit()
        print(f"Database '{SETTINGS.db_name}' ready.")
    finally:
        conn.close()


def create_tables() -> None:
    Base.metadata.create_all(bind=engine)
    print("Tables created.")


def seed() -> None:
    with SessionLocal() as db:
        if db.scalar(select(User).limit(1)) is not None:
            print("Already seeded. Skipping.")
            return

        admin = User(
            name="Chapter Admin",
            profession="Chapter Director",
            member_number="ADMIN001",
            password_hash=hash_password("admin123"),
            role=Role.admin,
        )
        db.add(admin)

        demo_members = [
            ("Aisha Khan", "Real Estate Consultant", "BNI001", "pass123"),
            ("Raj Malhotra", "Chartered Accountant", "BNI002", "pass123"),
            ("Sofia Reyes", "Graphic Designer", "BNI003", "pass123"),
            ("Daniel Wu", "Plumber", "BNI004", "pass123"),
            ("Meera Nair", "Event Planner", "BNI005", "pass123"),
            ("Tom Okafor", "Insurance Broker", "BNI006", "pass123"),
        ]
        members = [
            create_member(db, name=name, profession=prof, member_number=num, password=pw)
            for name, prof, num, pw in demo_members
        ]
        db.flush()

        meeting = Meeting(
            name="Weekly Meeting - Aug 6",
            date=datetime.date(2026, 8, 6),
        )
        db.add(meeting)
        db.flush()

        for i, member in enumerate(members):
            db.add(Attendance(meeting_id=meeting.id, user_id=member.id, present=(i % 5 != 0)))

        referrals = [
            (members[0], members[1], "Needs a mortgage broker for a client closing next month."),
            (members[1], members[2], "Startup looking for branding work."),
            (members[2], members[0], "Family relocating to the area, needs a property agent."),
            (members[3], members[4], "Corporate offsite to plan in Q3."),
            (members[4], members[5], "Renewing commercial policy, wants a second opinion."),
            (members[5], members[3], "Office renovation, needs a reliable plumber."),
        ]
        for sender, receiver, note in referrals:
            db.add(
                Referral(
                    meeting_id=meeting.id,
                    from_user_id=sender.id,
                    to_user_id=receiver.id,
                    note=note,
                )
            )
        db.commit()
        print(
            f"Seeded 1 admin, {len(members)} members, 1 meeting, attendance and "
            f"{len(referrals)} referrals.\n"
            "Sign in with member number BNI001 (password pass123) or ADMIN001 (admin123)."
        )


def main() -> None:
    parser = argparse.ArgumentParser()
    seed_help = "Only seed demo data, skip db/table creation"
    parser.add_argument("--seed-only", action="store_true", help=seed_help)
    args = parser.parse_args()

    if args.seed_only:
        seed()
        return
    create_database()
    create_tables()
    seed()


if __name__ == "__main__":
    sys.exit(main())
