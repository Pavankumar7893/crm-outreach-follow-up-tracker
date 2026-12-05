# CRM Outreach Follow-up Tracker

A local-first GTM operations utility for maintaining clean contact records, monitoring next steps, and recording where inbound requests should be routed.

## GTM operations use cases

- Keep contact records and lifecycle statuses organised.
- Maintain next-step dates and surface follow-ups due.
- Record basic inbound call/request details and the team responsible for handling them.
- Export contact records to CSV for review or CRM migration.
- Demonstrate workflow-routing logic through the included n8n template.

## Features

- SQLite contact database with email validation and duplicate-email protection.
- Contact status tracking: new, researched, ready, contacted, follow_up, paused, closed.
- Follow-up queue filtered by due date.
- Update contact status and next-follow-up dates.
- Inbound call log with caller, category, summary and assigned destination.
- CSV export.
- Importable n8n workflow for category-based inbound request routing.

## Tools and technologies

Python, SQLite / SQL, CSV, JSON, n8n workflow template, Git/GitHub.

## Quick start

```bash
python tracker.py init
python tracker.py add --name "Avery Morgan" --company "Northstar Studio" --email "avery@example.test" --category "Operations" --next-follow-up 2026-12-12
python tracker.py list
python tracker.py due --on 2026-12-12
python tracker.py log-call --caller "Jordan Lee" --category "Billing" --summary "Invoice question" --routed-to "Finance Team"
python tracker.py export contacts.csv
```

The default database is `crm_tracker.db` in the working directory.

## n8n routing workflow

Import `workflows/inbound-request-routing.json` into n8n. It accepts a webhook payload, validates required fields, maps the request category to a responsible internal team, and returns a routing decision. The workflow is inactive by default. Connect it to an authorised CRM or ticketing system only after testing with synthetic records.

Routing rules are documented in `config/routing_rules.json`. The Python CLI call log accepts a destination; the n8n workflow demonstrates category-to-team routing.

## Data safety

Sample records use fictional names and `.test` email domains. This is an operations demo, not a production CRM. It does not send messages, place or transfer calls, or transmit contact records to external services.

## Tests

```bash
python -m unittest discover -s tests -v
```
