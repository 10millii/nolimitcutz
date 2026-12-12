# NOLIMITCUTZ

A booking site for a single independent barber. The barber publishes working hours once, and clients book real open slots without a phone call.

Capstone project for IST300, Fall 2026. Solo build, directed through an AI agent.

**Live site.** https://nolimitcutz-26cf1b2bc1d0.herokuapp.com/ (Heroku, ADR 0006).

**Running it locally.** Follow "How to run it" below.

## Who it is for

- **The barber.** Sets weekly availability and a service list. Cancels a day in one action when school or fatigue gets in the way.
- **The client.** Picks a service, sees only times that actually fit, books, and can see a cancellation without being told.

## Status

| Gate | Document | Due | State |
| --- | --- | --- | --- |
| CP-M1 | `docs/01-concept-brief.md` | Sep 9 | Submitted |
| CP-M2 | `docs/02-prd.md` | Sep 27 | Draft v1 committed Oct 1 |
| CP-M3 | `docs/03-architecture.md`, `docs/design/architecture-map.md`, `docs/decisions/0003` | Oct 11 | Draft v1 committed Oct 20 |
| CP-M4 | `src/`, `tests/`, `docs/test-plan.md` | Nov 29 | MVP slice working, 138 tests passing |
| CP | Final repository, run locally from this README | Dec 11 | Submitted |
| DD | Demo and reflection videos | Dec 11 | In progress |

## Where things are

| Path | What it holds |
| --- | --- |
| `docs/backlog.md` | Stories and acceptance criteria, each traced to its source |
| `docs/research/` | Interview notes, said and did kept apart from my reading of it |
| `docs/decisions/` | One file per call that could have gone the other way |
| `CLAUDE.md` | Standing context and scope rules for the agent |
| `src/` | The Django application: `accounts` (sign in, roles) and `shop` (hours, services, slots, booking, closing a day) |
| `tests/` | The pytest suite, against real Postgres |
| `docs/test-plan.md` | Each MVP acceptance criterion beside its test, and what isn't covered |

## How to run it

**Access first.** The repository is private. If `git clone` says "Repository not found" or asks for a username, you haven't been added yet: ask for a collaborator invite, accept it from your GitHub email, and sign in to GitHub on your machine (`gh auth login`, or a personal access token as the password).

Written for macOS with [Homebrew](https://brew.sh). Needs Python 3.13 and PostgreSQL 17 (`brew install python@3.13 postgresql@17`, then `brew services start postgresql@17`). Tests run against real Postgres, never SQLite, because the double-booking guard is a Postgres constraint. On Linux, install the same versions from your package manager and make sure your user can run `createdb`.

```
git clone https://github.com/10millii/nolimitcutz && cd nolimitcutz
createdb nolimitcutz           # "already exists" is fine: carry on
python3.13 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env          # optional locally; every variable has a default
set -a; source .env; set +a   # nothing loads .env for you
.venv/bin/python manage.py migrate
.venv/bin/python manage.py create_barber --email you@example.com --name "Your name"   # asks for a password
.venv/bin/pytest              # expect "138 passed"
.venv/bin/python manage.py runserver
```

Then open http://127.0.0.1:8000/. The front page is the sign-in form. Sign in with the email and password you gave `create_barber`, set hours on **Hours** and add a service on **Services**. Clients sign up from the same front page and book under **Book**. Until the barber has set hours, the booking page says "No times are published yet". That's the empty state, not a fault.

**Environment.** `.env.example` names every variable the app reads, with what each is for. None is needed to run locally. `BARBER_PASSWORD` skips the password prompt in `create_barber`. `CALENDARIFIC_KEY` is only for `manage.py holidays` (D09), which the booking app never calls.

If tests fail with "connection refused" after a restart, Postgres may have left a stale lock file: check `pg_isready`, then `brew services restart postgresql@17`.

Database settings come from the standard `PG*` environment variables and default to a local database named `nolimitcutz`. On Heroku they come from `DATABASE_URL` instead (ADR 0006).
