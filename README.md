# BNI Referral Portal

A clean, responsive BNI-style referral portal. Members sign in, see their
attendance status and given/received referral counts, hand out referrals, and
browse their history. Admins manage members, meetings, attendance, and see
chapter-wide statistics.

## Stack

- **FastAPI** + **SQLAlchemy 2** + **MySQL** (PyMySQL)
- **Jinja2** templates (server-rendered pages)
- **Vanilla JS** + a custom dark-mode card-based CSS
- Token-based auth (`bcrypt` password hashing, DB-stored sessions)

## Architecture

```
app/
  api/        # thin routers (auth, dashboard, admin)
  services/   # all business logic lives here
  models/     # SQLAlchemy entities
  db/         # engine + session wiring
  core/       # config, logging
  templates/  # Jinja2 pages
  static/     # css + js
database/     # reference schema.sql
scripts/      # init_db.py (create db + seed)
tests/        # pytest suite
storage/photos/  # uploaded member photos (served at /media)
```

Routers stay thin; domain rules (duplicate member numbers, self-referrals,
admin-only actions) live in `services/`.

## Setup

```bash
cp .env.example .env        # edit DB_USER / DB_PASSWORD if needed
uv sync --python 3.12       # install deps
uv run python scripts/init_db.py   # create DB, tables, seed demo data
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000

Demo accounts:

| Role   | Member number | Password  |
|--------|---------------|-----------|
| Admin  | `ADMIN001`    | `admin123`|
| Member | `BNI001`      | `pass123` |

## Run tests & lint

```bash
uv run pytest -q
uv run ruff check app/ scripts/
```

## API surface

- `POST /api/auth/login` · `POST /api/auth/logout` · `GET /api/auth/me`
- `GET /api/dashboard` — profile, attendance status, counts, recent history
- `GET /api/members` — pickable members for the referral form
- `POST /api/referrals` · `GET /api/referrals`
- `GET|POST|PATCH|DELETE /api/admin/members` (multipart, optional photo upload)
- `GET|POST|PATCH|DELETE /api/admin/meetings`
- `GET|POST /api/admin/meetings/{id}/attendance`
- `GET /api/admin/referrals` · `GET /api/admin/stats`
