#!/usr/bin/env python3
"""Local-first CRM contact, follow-up, and inbound-call tracker."""
from __future__ import annotations
import argparse, csv, re, sqlite3
from datetime import date, datetime, timezone
from pathlib import Path

STATUSES = ("new", "researched", "ready", "contacted", "follow_up", "paused", "closed")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

def normalize_text(value: str | None) -> str:
    return " ".join((value or "").strip().split())

def normalize_email(value: str | None) -> str:
    return normalize_text(value).lower()

def normalize_phone(value: str | None) -> str:
    raw = normalize_text(value)
    digits = re.sub(r"\D", "", raw)
    return (("+" if raw.startswith("+") else "") + digits) if digits else ""

def validate_date(value: str | None) -> str | None:
    if value is None: return None
    try: return date.fromisoformat(value).isoformat()
    except ValueError as exc: raise ValueError("Date must use YYYY-MM-DD format.") from exc

def validate_contact(name: str, company: str, email: str, phone: str) -> None:
    if not name: raise ValueError("Contact name is required.")
    if not company: raise ValueError("Company is required.")
    if email and not EMAIL_RE.fullmatch(email): raise ValueError("Email format is invalid.")
    digits = re.sub(r"\D", "", phone)
    if phone and not 7 <= len(digits) <= 15: raise ValueError("Phone must contain 7–15 digits.")
    if not email and not phone: raise ValueError("Provide at least one contact method: email or phone.")

def connect(db_path: str | Path) -> sqlite3.Connection:
    return sqlite3.connect(str(db_path))

def init_db(db_path: str | Path) -> None:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    with connect(db_path) as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS contacts (
          id INTEGER PRIMARY KEY AUTOINCREMENT, full_name TEXT NOT NULL,
          company TEXT NOT NULL, email TEXT, phone TEXT, category TEXT, source TEXT,
          status TEXT NOT NULL DEFAULT 'new', next_follow_up TEXT, notes TEXT,
          created_at TEXT NOT NULL
        );
        CREATE UNIQUE INDEX IF NOT EXISTS idx_contacts_email_unique
          ON contacts(email) WHERE email IS NOT NULL AND email <> '';
        CREATE INDEX IF NOT EXISTS idx_contacts_follow_up ON contacts(next_follow_up, status);
        CREATE TABLE IF NOT EXISTS call_logs (
          id INTEGER PRIMARY KEY AUTOINCREMENT, caller_name TEXT NOT NULL,
          category TEXT NOT NULL, summary TEXT NOT NULL, routed_to TEXT NOT NULL,
          created_at TEXT NOT NULL
        );
        """)

def add_contact(db_path: str | Path, *, full_name: str, company: str, email: str = "",
                phone: str = "", category: str = "", source: str = "",
                next_follow_up: str | None = None, notes: str = "") -> int:
    name, company = normalize_text(full_name), normalize_text(company)
    email, phone = normalize_email(email), normalize_phone(phone)
    validate_contact(name, company, email, phone)
    next_follow_up = validate_date(next_follow_up)
    with connect(db_path) as db:
        cur = db.execute("""INSERT INTO contacts
          (full_name, company, email, phone, category, source, next_follow_up, notes, created_at)
          VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
          (name, company, email, phone, normalize_text(category), normalize_text(source),
           next_follow_up, normalize_text(notes), datetime.now(timezone.utc).isoformat()))
        return int(cur.lastrowid)

def list_contacts(db_path: str | Path, status: str | None = None) -> list[dict]:
    if status and status not in STATUSES: raise ValueError(f"Status must be one of: {', '.join(STATUSES)}")
    with connect(db_path) as db:
        rows = db.execute("SELECT * FROM contacts WHERE status = ? ORDER BY full_name", (status,)).fetchall() if status else db.execute("SELECT * FROM contacts ORDER BY full_name").fetchall()
        names = [col[0] for col in db.execute("SELECT * FROM contacts LIMIT 0").description]
    return [dict(zip(names, row)) for row in rows]

def due_followups(db_path: str | Path, on_date: str) -> list[dict]:
    on_date = validate_date(on_date) or ""
    with connect(db_path) as db:
        rows = db.execute("""SELECT * FROM contacts WHERE next_follow_up IS NOT NULL
          AND next_follow_up <= ? AND status NOT IN ('paused', 'closed') ORDER BY next_follow_up, full_name""", (on_date,)).fetchall()
        names = [col[0] for col in db.execute("SELECT * FROM contacts LIMIT 0").description]
    return [dict(zip(names, row)) for row in rows]

def update_contact(db_path: str | Path, contact_id: int, *, status: str | None = None,
                   next_follow_up: str | None = None) -> None:
    if status is not None and status not in STATUSES: raise ValueError(f"Status must be one of: {', '.join(STATUSES)}")
    next_follow_up = validate_date(next_follow_up)
    updates, values = [], []
    if status is not None: updates.append("status = ?"); values.append(status)
    if next_follow_up is not None: updates.append("next_follow_up = ?"); values.append(next_follow_up)
    if not updates: raise ValueError("Provide status and/or next_follow_up.")
    values.append(contact_id)
    with connect(db_path) as db:
        cur = db.execute(f"UPDATE contacts SET {', '.join(updates)} WHERE id = ?", values)
        if cur.rowcount == 0: raise ValueError(f"Contact ID {contact_id} was not found.")

def log_inbound_call(db_path: str | Path, *, caller_name: str, category: str,
                     summary: str, routed_to: str) -> int:
    values = [normalize_text(v) for v in (caller_name, category, summary, routed_to)]
    if not all(values): raise ValueError("Caller, category, summary, and routed-to fields are required.")
    with connect(db_path) as db:
        cur = db.execute("""INSERT INTO call_logs (caller_name, category, summary, routed_to, created_at)
          VALUES (?, ?, ?, ?, ?)""", (*values, datetime.now(timezone.utc).isoformat()))
        return int(cur.lastrowid)

def export_contacts(db_path: str | Path, output_path: str | Path) -> int:
    rows = list_contacts(db_path)
    fields = ["id", "full_name", "company", "email", "phone", "category", "source", "status", "next_follow_up", "notes", "created_at"]
    with Path(output_path).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields); writer.writeheader(); writer.writerows(rows)
    return len(rows)

def parser_for_cli():
    parser = argparse.ArgumentParser(description="Manage a local CRM contact and follow-up list.")
    parser.add_argument("--db", default="crm_tracker.db", help="SQLite database path")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init")
    add = sub.add_parser("add"); add.add_argument("--name", required=True); add.add_argument("--company", required=True)
    for arg in ("email", "phone", "category", "source", "next-follow-up", "notes"):
        add.add_argument("--" + arg, default=None if arg == "next-follow-up" else "")
    ls = sub.add_parser("list"); ls.add_argument("--status", choices=STATUSES)
    due = sub.add_parser("due"); due.add_argument("--on", required=True)
    upd = sub.add_parser("update"); upd.add_argument("contact_id", type=int); upd.add_argument("--status", choices=STATUSES); upd.add_argument("--next-follow-up")
    call = sub.add_parser("log-call")
    call.add_argument("--caller", required=True); call.add_argument("--category", required=True)
    call.add_argument("--summary", required=True); call.add_argument("--routed-to", required=True)
    exp = sub.add_parser("export"); exp.add_argument("output_csv")
    return parser

def main() -> int:
    parser = parser_for_cli(); args = parser.parse_args()
    try:
        if args.command == "init":
            init_db(args.db); print(f"Database ready: {args.db}")
        elif args.command == "add":
            init_db(args.db)
            cid = add_contact(args.db, full_name=args.name, company=args.company, email=args.email,
                phone=args.phone, category=args.category, source=args.source,
                next_follow_up=args.next_follow_up, notes=args.notes)
            print(f"Contact created with ID {cid}")
        elif args.command == "list": print(list_contacts(args.db, args.status))
        elif args.command == "due": print(due_followups(args.db, args.on))
        elif args.command == "update":
            update_contact(args.db, args.contact_id, status=args.status, next_follow_up=args.next_follow_up)
            print("Contact updated")
        elif args.command == "log-call":
            call_id = log_inbound_call(args.db, caller_name=args.caller, category=args.category,
                summary=args.summary, routed_to=args.routed_to)
            print(f"Call log created with ID {call_id}")
        elif args.command == "export":
            print(f"Exported {export_contacts(args.db, args.output_csv)} contacts")
    except (OSError, ValueError, sqlite3.IntegrityError) as exc:
        parser.error(str(exc))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
