# NOLIMITCUTZ

A booking site for a single independent barber. The barber publishes working hours once, and clients book real open slots without a phone call.

Capstone project for IST300, Fall 2026. Solo build, directed through an AI agent.

**Live URL.** Not deployed yet. Target: Dec 11, 2026.

## Who it is for

- **The barber.** Sets weekly availability and a service list. Cancels a day in one action when school or fatigue gets in the way.
- **The client.** Picks a service, sees only times that actually fit, books, and can see a cancellation without being told.

## Status

| Gate | Document | Due | State |
| --- | --- | --- | --- |
| CP-M1 | `docs/01-concept-brief.md` | Sep 9 | Submitted |
| CP-M2 | `docs/02-prd.md` | Sep 27 | Draft v1 committed Oct 1 |
| CP-M3 | `docs/03-architecture.md`, `docs/design/architecture-map.md`, `docs/decisions/0003` | Oct 11 | Draft v1 committed Oct 20 |
| CP-M4 | Working app plus tests | Nov 22 | Not started |
| CP plus DD | Final, live URL, demo | Dec 11 | Not started |

## Where things are

| Path | What it holds |
| --- | --- |
| `docs/backlog.md` | Stories and acceptance criteria, each traced to its source |
| `docs/research/` | Interview notes, said and did kept apart from my reading of it |
| `docs/decisions/` | One file per call that could have gone the other way |
| `CLAUDE.md` | Standing context and scope rules for the agent |
| `src/`, `tests/` | The application. Empty until Week 9 |

## How to run it

Needs Python 3.13 and PostgreSQL 17 (`brew install python@3.13 postgresql@17`, then `brew services start postgresql@17`). Tests run against real Postgres, never SQLite, because the double-booking guard is a Postgres constraint.

```
createdb nolimitcutz
python3.13 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py create_barber --email you@example.com --name "Your name"
.venv/bin/pytest
.venv/bin/python manage.py runserver
```

Database settings come from the standard `PG*` environment variables and default to a local database named `nolimitcutz`. On Heroku they come from `DATABASE_URL` instead (ADR 0006).
