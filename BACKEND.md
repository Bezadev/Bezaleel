# Portfolio Backend

This project uses a small Python REST API with SQLite for contact submissions and the private admin dashboard.

## Run Locally

PowerShell:

```powershell
$env:PORTFOLIO_ADMIN_TOKEN = "replace-with-a-long-random-secret"
python server.py
```

Open:

- Portfolio: `http://127.0.0.1:8000/portfolio.html`
- Dashboard: `http://127.0.0.1:8000/dashboard.html`

Paste the same `PORTFOLIO_ADMIN_TOKEN` into the dashboard unlock form.

## Environment Variables

- `PORTFOLIO_ADMIN_TOKEN`: required admin secret for dashboard API actions.
- `PORTFOLIO_DATABASE`: optional SQLite path. Defaults to `data/portfolio.db`.
- `PORTFOLIO_HOST`: optional host. Defaults to `127.0.0.1`.
- `PORTFOLIO_PORT`: optional port. Defaults to `8000`.
- `PORTFOLIO_ALLOWED_ORIGINS`: optional comma-separated CORS origins.

## REST API

Public:

- `POST /api/contact`
  - JSON body: `{ "name": "...", "email": "...", "message": "..." }`
  - Stores a new unread message.

Admin, requires `X-Admin-Token` header:

- `GET /api/messages?search=term`
  - Returns total count, unread count, and matching messages.
- `PATCH /api/messages/:id`
  - JSON body: `{ "is_read": true }` or `{ "is_read": false }`
- `DELETE /api/messages/:id`
  - Deletes one message.

## Database

SQLite database file:

```text
data/portfolio.db
```

Table:

```sql
contact_messages (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  email TEXT NOT NULL,
  message TEXT NOT NULL,
  is_read INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
)
```
