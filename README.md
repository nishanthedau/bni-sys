# BNI Referral Portal

A mobile-first, high-contrast BNI-style referral portal built for members of
any age — big text, big buttons, everything works on a phone.

Members sign in with their member number, see their attendance status and
given/received counts, hand out referrals, and post referral requests.
Admins manage members, meetings and attendance, and get full visibility into
portal usage: **who logs in, from where (IP / ISP / city / country), on which
device / OS / browser, screen size, timezone and language**.

## Storage

The spreadsheet *is* the database. Two backends are available:

| Backend | When to use |
|---------|-------------|
| `memory` | Demo / development. Data lives in RAM, seeded automatically, reset on restart. |
| `sheets` | Production. Every tab in the Google Sheet is a table, every row a record. |

Demo mode is the default so the app runs with zero setup.

## Stack

- **FastAPI** + **Jinja2** templates (server-rendered pages)
- **Vanilla JS** + a mobile-first card-based CSS
- **Google Sheets** via `gspread` (tab-per-table data layer)
- Token-based auth (`bcrypt` password hashing, sessions stored in a sheet tab)

## Architecture

```
app/
  api/        # thin routers (auth, dashboard, admin)
  services/   # business logic + tracking/analytics
  models/     # sheet tab schema (the "database" definition)
  db/         # Store abstraction: memory + Google Sheets backends
  core/       # config, logging
  templates/  # Jinja2 pages
  static/     # css + js
scripts/      # init_sheet.py + setup_google.md (Google setup guide)
tests/        # pytest suite (runs against the in-memory backend)
storage/photos/  # uploaded member photos (served at /media)
```

Routers stay thin; domain rules (duplicate member numbers, self-referrals,
admin-only actions) live in `services/`. The `Store` layer keeps services
identical whether the sheet is real Google Sheets or the in-memory stand-in.

## Setup (demo mode, zero config)

```bash
cp .env.example .env        # STORAGE_BACKEND defaults to memory
uv sync --python 3.12
uv run uvicorn app.main:app --host 127.0.0.1 --port 8010
```

Open http://127.0.0.1:8010

Demo accounts:

| Role   | Member number | Password  |
|--------|---------------|-----------|
| Admin  | `ADMIN001`    | `admin123`|
| Member | `BNI001`      | `pass123` |

## Setup (Google Sheets backend)

Follow [scripts/setup_google.md](scripts/setup_google.md): create a service
account, share a spreadsheet with it, then set in `.env`:

```
STORAGE_BACKEND=sheets
GOOGLE_SHEET_ID=<spreadsheet id from the URL>
GOOGLE_CREDENTIALS_PATH=storage/credentials.json
```

Tabs are created automatically on first startup (or run
`uv run python scripts/init_sheet.py <sheet-id>`).

## Tracking & analytics

On every sign-in the portal records: IP, ISP, city, country (via the free
ip-api.com endpoint for public IPs), device/OS/browser (parsed from the
User-Agent), and screen size / timezone / language (volunteered by the browser).
Every member action — sign-in, sign-out, give referral, close a referral,
post/fulfill a request — is logged with the same device context. **Failed
sign-in attempts are recorded too.** The admin **Tracking** tab shows
breakdowns by member, day, device, browser, OS, city, country and ISP, plus
live sessions and recent activity.

Referrals carry a status (`open` → `closed`): the receiving member marks a
referral as done, and the dashboard nags them about anything still open.

The portal is a **PWA** — on a phone, "Add to home screen" installs it like a
native app, and the shell loads instantly from the service-worker cache.

Disable IP lookups with `IP_LOOKUP_ENABLED=false` in `.env`.

## Run tests & lint

```bash
uv run pytest -q
uv run ruff check app/ scripts/ tests/
```

## API surface

- `POST /api/auth/login` · `POST /api/auth/logout` · `GET /api/auth/me`
- `GET /api/dashboard` — profile, attendance status, counts, recent history
- `GET /api/members` — pickable members for the referral form
- `POST /api/referrals` · `GET /api/referrals` · `POST /api/referrals/{id}/close`
- `POST /api/referral-requests` · `GET /api/referral-requests`
- `POST /api/referral-requests/{id}/fulfill`
- `GET|POST|PATCH|DELETE /api/admin/members` (multipart, optional photo upload)
- `GET|POST|PATCH|DELETE /api/admin/meetings`
- `GET|POST /api/admin/meetings/{id}/attendance`
- `GET /api/admin/referrals` · `GET /api/admin/requests` · `GET /api/admin/stats`
- `GET /api/admin/analytics` · `GET /api/admin/logins` · `GET /api/admin/activity` · `GET /api/admin/sessions`
