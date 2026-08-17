# Google Sheets setup

The portal uses a Google Spreadsheet as its database. Each tab is a table.
You need a **service account** (not your personal account) and a **shared sheet**.

## 1. Create the service account

1. Go to https://console.cloud.google.com and create a project (e.g. `bni-portal`).
2. Enable the **Google Sheets API**:
   APIs & Services → Library → search "Google Sheets API" → Enable.
3. Enable the **Google Drive API** too (the app creates tabs, which needs Drive scope).
4. Create credentials:
   APIs & Services → Credentials → **Create credentials** → **Service account**.
   Name it `bni-portal`, no roles needed.
5. Open the service account, go to the **Keys** tab → **Add key** → **Create new key** →
   choose **JSON**. A file downloads — this is your `credentials.json`.
6. Move it to `storage/credentials.json` in this project
   (path is configurable via `GOOGLE_CREDENTIALS_PATH` in `.env`).

## 2. Create & share the spreadsheet

1. Create a new spreadsheet at https://sheets.new (e.g. `BNI Referral Portal`).
2. Note the spreadsheet id from the URL:
   `https://docs.google.com/spreadsheets/d/<THIS_IS_THE_ID>/edit`
3. Click **Share**, add the service account email
   (from step 5, looks like `bni-portal@<project>.iam.gserviceaccount.com`)
   with **Editor** access.
4. Put the spreadsheet id in `.env`:

   ```
   STORAGE_BACKEND=sheets
   GOOGLE_SHEET_ID=<the id from the URL>
   GOOGLE_CREDENTIALS_PATH=storage/credentials.json
   ```

## 3. Initialise

The app creates any missing tabs (with the correct headers) automatically on
first startup. You can also run it explicitly:

```sh
uv run python scripts/init_sheet.py <sheet-id>
```

Tabs created: `Members`, `Meetings`, `Attendance`, `Referrals`, `Requests`,
`Sessions`, `Logins`, `Activity`.

## Notes

- Every tab starts with a header row; the app writes rows below it.
  You can edit the sheet directly in Google Sheets and the portal reflects it
  on the next request — but keep the headers and member numbers intact.
- Login/IP lookups use the free ip-api.com endpoint (HTTP only). Disable with
  `IP_LOOKUP_ENABLED=false` if it's blocked on your network.
