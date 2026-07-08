import hmac
import json
import os
import re
import sqlite3
import time
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATABASE_PATH = Path(os.environ.get("PORTFOLIO_DATABASE", DATA_DIR / "portfolio.db"))
ADMIN_TOKEN = os.environ.get("PORTFOLIO_ADMIN_TOKEN", "")
HOST = os.environ.get("PORTFOLIO_HOST", "127.0.0.1")
PORT = int(os.environ.get("PORTFOLIO_PORT", "8000"))
ALLOWED_ORIGINS = {
    origin.strip()
    for origin in os.environ.get(
        "PORTFOLIO_ALLOWED_ORIGINS",
        "http://127.0.0.1:8000,http://localhost:8000,null",
    ).split(",")
    if origin.strip()
}

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
RATE_LIMIT_WINDOW_SECONDS = 60
RATE_LIMIT_MAX_SUBMISSIONS = 5
RATE_LIMIT_BUCKETS = {}


def connect_db():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with connect_db() as db:
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS contact_messages (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              name TEXT NOT NULL,
              email TEXT NOT NULL,
              message TEXT NOT NULL,
              is_read INTEGER NOT NULL DEFAULT 0,
              created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
              updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
            )
            """
        )
        db.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_contact_messages_created_at
            ON contact_messages(created_at DESC)
            """
        )
        db.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_contact_messages_is_read
            ON contact_messages(is_read)
            """
        )


def row_to_message(row):
    return {
        "id": row["id"],
        "name": row["name"],
        "email": row["email"],
        "message": row["message"],
        "is_read": bool(row["is_read"]),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def validate_contact_payload(payload):
    name = str(payload.get("name", "")).strip()
    email = str(payload.get("email", "")).strip().lower()
    message = str(payload.get("message", "")).strip()
    errors = {}

    if not 2 <= len(name) <= 120:
        errors["name"] = "Name must be between 2 and 120 characters."

    if not EMAIL_RE.match(email) or len(email) > 254:
        errors["email"] = "Enter a valid email address."

    if not 10 <= len(message) <= 5000:
        errors["message"] = "Message must be between 10 and 5000 characters."

    return {"name": name, "email": email, "message": message}, errors


def rate_limit_key(handler):
    forwarded_for = handler.headers.get("X-Forwarded-For", "")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    return handler.client_address[0]


def is_rate_limited(handler):
    now = time.time()
    key = rate_limit_key(handler)
    bucket = [
        timestamp
        for timestamp in RATE_LIMIT_BUCKETS.get(key, [])
        if now - timestamp < RATE_LIMIT_WINDOW_SECONDS
    ]
    RATE_LIMIT_BUCKETS[key] = bucket

    if len(bucket) >= RATE_LIMIT_MAX_SUBMISSIONS:
        return True

    bucket.append(now)
    return False


class PortfolioHandler(SimpleHTTPRequestHandler):
    server_version = "PortfolioServer/1.0"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(BASE_DIR), **kwargs)

    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header("Cache-Control", "no-store" if self.path.startswith("/api/") else "no-cache")

        origin = self.headers.get("Origin")
        if origin in ALLOWED_ORIGINS:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
        elif origin == "null" and "null" in ALLOWED_ORIGINS:
            self.send_header("Access-Control-Allow-Origin", "null")
            self.send_header("Vary", "Origin")

        self.send_header("Access-Control-Allow-Methods", "GET, POST, PATCH, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Admin-Token")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(HTTPStatus.NO_CONTENT)
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)

        if parsed.path == "/api/health":
            return self.send_json({"ok": True})

        if parsed.path == "/api/messages":
            return self.handle_list_messages(parsed)

        return super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)

        if parsed.path == "/api/contact":
            return self.handle_create_message()

        self.send_json({"error": "Not found"}, HTTPStatus.NOT_FOUND)

    def do_PATCH(self):
        parsed = urlparse(self.path)
        message_id = self.extract_message_id(parsed.path)

        if message_id is not None:
            return self.handle_update_message(message_id)

        self.send_json({"error": "Not found"}, HTTPStatus.NOT_FOUND)

    def do_DELETE(self):
        parsed = urlparse(self.path)
        message_id = self.extract_message_id(parsed.path)

        if message_id is not None:
            return self.handle_delete_message(message_id)

        self.send_json({"error": "Not found"}, HTTPStatus.NOT_FOUND)

    def extract_message_id(self, path):
        prefix = "/api/messages/"
        if not path.startswith(prefix):
            return None

        raw_id = path.removeprefix(prefix)
        if not raw_id.isdigit():
            return None

        return int(raw_id)

    def require_admin(self):
        provided_token = self.headers.get("X-Admin-Token", "")

        if not ADMIN_TOKEN:
            self.send_json(
                {"error": "Server admin token is not configured."},
                HTTPStatus.INTERNAL_SERVER_ERROR,
            )
            return False

        if not hmac.compare_digest(provided_token, ADMIN_TOKEN):
            self.send_json({"error": "Unauthorized"}, HTTPStatus.UNAUTHORIZED)
            return False

        return True

    def read_json(self):
        content_type = self.headers.get("Content-Type", "")
        if "application/json" not in content_type:
            raise ValueError("Content-Type must be application/json.")

        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > 20_000:
            raise ValueError("Request body is empty or too large.")

        return json.loads(self.rfile.read(length).decode("utf-8"))

    def handle_create_message(self):
        if is_rate_limited(self):
            return self.send_json(
                {"error": "Too many submissions. Please try again later."},
                HTTPStatus.TOO_MANY_REQUESTS,
            )

        try:
            payload = self.read_json()
        except (json.JSONDecodeError, UnicodeDecodeError, ValueError) as error:
            return self.send_json({"error": str(error)}, HTTPStatus.BAD_REQUEST)

        data, errors = validate_contact_payload(payload)
        if errors:
            return self.send_json({"error": "Validation failed", "fields": errors}, HTTPStatus.BAD_REQUEST)

        with connect_db() as db:
            cursor = db.execute(
                """
                INSERT INTO contact_messages (name, email, message)
                VALUES (?, ?, ?)
                """,
                (data["name"], data["email"], data["message"]),
            )
            row = db.execute(
                "SELECT * FROM contact_messages WHERE id = ?",
                (cursor.lastrowid,),
            ).fetchone()

        self.send_json({"message": row_to_message(row)}, HTTPStatus.CREATED)

    def handle_list_messages(self, parsed):
        if not self.require_admin():
            return

        params = parse_qs(parsed.query)
        search = params.get("search", [""])[0].strip()

        with connect_db() as db:
            total = db.execute("SELECT COUNT(*) FROM contact_messages").fetchone()[0]
            unread_total = db.execute(
                "SELECT COUNT(*) FROM contact_messages WHERE is_read = 0"
            ).fetchone()[0]

            if search:
                like_search = f"%{search}%"
                rows = db.execute(
                    """
                    SELECT * FROM contact_messages
                    WHERE name LIKE ? OR email LIKE ? OR message LIKE ?
                    ORDER BY created_at DESC, id DESC
                    """,
                    (like_search, like_search, like_search),
                ).fetchall()
            else:
                rows = db.execute(
                    """
                    SELECT * FROM contact_messages
                    ORDER BY created_at DESC, id DESC
                    """
                ).fetchall()

        self.send_json(
            {
                "total": total,
                "unread_total": unread_total,
                "messages": [row_to_message(row) for row in rows],
            }
        )

    def handle_update_message(self, message_id):
        if not self.require_admin():
            return

        try:
            payload = self.read_json()
        except (json.JSONDecodeError, UnicodeDecodeError, ValueError) as error:
            return self.send_json({"error": str(error)}, HTTPStatus.BAD_REQUEST)

        if "is_read" not in payload or not isinstance(payload["is_read"], bool):
            return self.send_json(
                {"error": "is_read must be a boolean."},
                HTTPStatus.BAD_REQUEST,
            )

        with connect_db() as db:
            cursor = db.execute(
                """
                UPDATE contact_messages
                SET is_read = ?,
                    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE id = ?
                """,
                (1 if payload["is_read"] else 0, message_id),
            )
            if cursor.rowcount == 0:
                return self.send_json({"error": "Message not found"}, HTTPStatus.NOT_FOUND)

            row = db.execute(
                "SELECT * FROM contact_messages WHERE id = ?",
                (message_id,),
            ).fetchone()

        self.send_json({"message": row_to_message(row)})

    def handle_delete_message(self, message_id):
        if not self.require_admin():
            return

        with connect_db() as db:
            cursor = db.execute(
                "DELETE FROM contact_messages WHERE id = ?",
                (message_id,),
            )

        if cursor.rowcount == 0:
            return self.send_json({"error": "Message not found"}, HTTPStatus.NOT_FOUND)

        self.send_json({"ok": True})

    # ============ Projects Handlers ============

    def send_json(self, payload, status=HTTPStatus.OK):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main():
    if not ADMIN_TOKEN:
        raise SystemExit(
            "Set PORTFOLIO_ADMIN_TOKEN before starting the server. "
            "Example: $env:PORTFOLIO_ADMIN_TOKEN='change-this-long-secret'; python server.py"
        )

    initialize_database()
    server = ThreadingHTTPServer((HOST, PORT), PortfolioHandler)
    print(f"Portfolio server running at http://{HOST}:{PORT}/portfolio.html")
    print(f"Admin dashboard running at http://{HOST}:{PORT}/dashboard.html")
    server.serve_forever()


if __name__ == "__main__":
    main()
