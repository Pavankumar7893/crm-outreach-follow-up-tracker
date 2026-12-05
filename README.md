# CRM Outreach Follow-up Tracker

A small local-first contact and follow-up tracker built with Python's standard library and SQLite.

## Features
- Add and list contact records with consistent fields.
- Track contact status and next follow-up date.
- List follow-ups due on a selected date.
- Update status and follow-up date.
- Log incoming calls with category, summary, and routing destination.
- Export contact records to CSV.

The application does **not** send email, make calls, scrape prospects, or connect to external services. The SQLite database stays on the local machine.

## Requirements
- Python 3.10+
- Standard library only; no third-party packages

## Quick start
```bash
python tracker.py init
python tracker.py add --name "Avery Morgan" --company "Northstar Studio" --email "avery@example.test" --phone "+1-202-555-0101" --category "Operations"
python tracker.py list
python tracker.py due --on 2026-12-10
python tracker.py update 1 --status follow_up --next-follow-up 2026-12-15
python tracker.py log-call --caller "Jordan Lee" --category "Billing" --summary "Asked for billing support" --routed-to "Billing Team"
python tracker.py export contacts.csv
```

The default database is `crm_tracker.db` in the current directory. Pass `--db path/to/file.db` before a command to select another location.

## Contact statuses
`new`, `researched`, `ready`, `contacted`, `follow_up`, `paused`, `closed`.

## Data-quality safeguards
- Contact name and company are required.
- Email is lowercased and checked for basic syntax.
- Phone numbers are normalized and checked for 7–15 digits.
- At least one contact method is required.
- Dates use ISO format (`YYYY-MM-DD`).
- Duplicate non-empty email addresses are rejected.
- SQL values are passed as parameters.

## Tests
```bash
python -m unittest discover -s tests -v
```

Independent portfolio project demonstrating structured data entry, record maintenance, follow-up tracking, basic call-routing logs, CSV export, and local data storage. Synthetic sample data only; this is a learning/demo tool, not a production CRM.
