# 03 · Technical Architecture Document

**Gate.** CP-M3, due Sun Oct 11
**Status.** Draft v1, Oct 20 2026. Living document; a changed decision gets a new record in `docs/decisions/`, never a silent edit.
**Inputs.** `docs/02-prd.md`, `docs/backlog.md`, `docs/decisions/0001` to `0006`
**Map.** `docs/design/architecture-map.md`

Scope is the MVP slice only: US-05, US-03, US-04, US-01, US-02. Nothing from the Should, Could or Won't columns is on the map.

Items marked **[CONFIRM]** are defaults I chose because the evidence is silent. **[DECIDE]** marks a call that is still open.

---

## 1 · The shape in one paragraph

One Django project, one web process, one PostgreSQL database. Every page is rendered on the server. HTMX swaps one fragment, the list of open times, so the client can change service or day without a full reload. There is no API layer, no frontend build, no queue, no cache and no outbound messaging. The two hard guarantees, "nothing active overlaps" and "every date reads as weekday plus full date", each live in exactly one place: the first in a Postgres exclusion constraint, the second in one template filter.

## 2 · Components, and the requirement each one serves

The rule: a box that can't name its requirement doesn't go on the map.

| Component | What it is | Serves |
|---|---|---|
| Browser | Phone first, 375px. Plain HTML forms plus `htmx.min.js` | NFR phone first; US-03 |
| Auth and roles | Django auth, a custom user model with `role = barber \| client`. Session cookies. One barber created by seed data, clients self-register | PRD §3, §8.8 |
| Barber views | Hours form, services list and form, close-a-day form | US-05, US-01 |
| Client views | Booking page, times fragment (HTMX), confirm page, appointments page | US-03, US-04, US-02 |
| Slot generator | Pure Python function, no database access, no `now()` | US-03; CLAUDE.md; success measure 5 |
| Day window adapter | Turns a weekday's local hours plus the shop timezone into UTC instants for one date | PRD §8.7; DST case in success measure 5 |
| Close-day service | One function, one transaction: cancel the day's appointments, insert a closure row the constraint covers | US-01; PRD §8.3; ADR 0004 |
| `booking_date` filter | The only way a template may print a booking time. Weekday, full date, time, "in N days" | US-04; PRD §8.6; success measure 3 |
| PostgreSQL | Tables in §3, exclusion constraint on bookings | NFR integrity; ADR 0002; success measure 4 |
| Host | Heroku: one web process plus Heroku Postgres (ADR 0006) | NFR deployment, live URL by Dec 11 |
| pytest suite | Slot unit tests, DST test, two concurrency tests, bare-times scan | NFR testing; success measures 3–5 |

### Deliberately not on the map

Email or SMS sender, payment provider, SimplyBook sync, REST API, JavaScript framework, background worker, cache, second barber. Each one is either a PRD non-goal or not needed by any slice story.

## 3 · Data model

All `DateTimeField`s are UTC (`USE_TZ = True`). Converting to and from shop time happens only in the day window adapter and the `booking_date` filter.

| Table | Fields | Notes |
|---|---|---|
| `User` | Django auth fields, `role` | Custom user model from the first migration. Django makes swapping it in later painful, so this is decided now. |
| `WeeklyHours` | `weekday` (0–6), `opens_at`, `closes_at` (local wall-clock `TimeField`) | Unique on `weekday`. One window per day (PRD §8.14). A missing row means closed. |
| `Service` | `name`, `duration_minutes`, `price` (decimal, shown only, never charged), `is_active` | Turned off rather than deleted, so old bookings keep their service. |
| `Booking` | `kind` (`appointment` \| `closure`), `client` FK, `service` FK, `starts_at`, `ends_at`, `status` (`active` \| `cancelled`), `cancelled_at`, `cancelled_by` (`barber` \| `client`), `created_at` | One table for all reserved time (ADR 0004). `client` and `service` are required for appointments and empty for closures, enforced by a check constraint. A closure spans the whole shop-local day in UTC (23 or 25 hours on DST days). `ends_at` is stored, not computed, so editing a service's duration later doesn't change existing bookings. |

Shop timezone: a single Django setting, `SHOP_TIMEZONE = "America/New_York"`, with no UI (PRD §8.7, confirmed with the barber). Trade-off: changing it means a redeploy, which is fine for one shop that won't move.

Every query that means "appointments" filters `kind = 'appointment'`. That is the ongoing cost of ADR 0004. A model manager (`Booking.appointments`) keeps the filter in one place.

### The integrity constraint (ADR 0002, extended by 0004)

```sql
EXCLUDE USING gist (tstzrange(starts_at, ends_at, '[)') WITH &&)
WHERE (status = 'active')
```

Declared through Django's `django.contrib.postgres.constraints.ExclusionConstraint`, so it lives in a migration, not in hand-run SQL. Half-open `[)` means a 2:00 to 2:30 booking and a 2:30 to 3:00 booking don't collide. Cancelled rows are excluded by the `WHERE`, so cancelling frees the time with no extra code (PRD §8.2). Because closures are rows in the same table, the constraint also refuses any appointment on a closed day.

For a future second barber the constraint would gain `barber_id WITH =`, which needs the `btree_gist` extension. That is not built now. Nothing in this design rules it out.

## 4 · The slot generator

```python
def candidate_starts(
    windows: list[tuple[datetime, datetime]],   # UTC, from the day window adapter
    busy: list[tuple[datetime, datetime]],      # UTC, active rows that day, appointments and closures
    duration: timedelta,
    step: timedelta,                            # 15 minutes, PRD §8.13
    not_before: datetime,                       # UTC; passed in so the function never calls now()
    buffer: timedelta = timedelta(0),           # ADR 0005; fixed at 0 until US-09
) -> list[datetime]:                            # UTC start times
```

A start `s` is returned if `s >= not_before`, `[s, s + duration)` sits fully inside one window (fit-to-close, PRD §8.1), and `[s, s + duration + buffer)` overlaps no busy interval once each busy interval is extended by `buffer` at its end. The new booking carries its own trailing buffer too, so a gap is kept after every appointment, before and after the new one (PRD §8.1). Found while writing the US-09 example as a test, Oct 26.

- **Buffer.** In the signature from day one, per CLAUDE.md and ADR 0005. Callers pass 0 until US-09. When US-09 makes it non-zero, the exclusion constraint has to account for it too, or the generator and the database will disagree about what counts as overlap. ADR 0005 records that obligation.
- **DST.** The function works only in UTC, so it never sees a 23 or 25 hour day. The adapter does: Nov 1 2026, 10am to 6pm local becomes a different UTC offset than Oct 31. Both are tested.
- **Closures.** No special case. A closure is a busy interval covering the whole day, so nothing fits.
- **Horizon.** The day picker offers today to one calendar month ahead (PRD §8.11). `not_before` is now (PRD §8.12).

## 5 · Trace: US-03, a client books a slot

The hop-by-hop walk from the Lab 4 exercise, re-run against this design.

1. **Browser → Django.** The client opens `GET /book/`. Session middleware loads the user, and a role check refuses anyone who isn't a client.
2. **Django → Postgres → template.** The view reads active services and whether any `WeeklyHours` exist. If there are no hours, it renders the "no times are published" empty state (US-05 negative). If there are, it renders a service picker and a day picker covering the next month.
3. **Browser → Django (HTMX).** Picking a service or day fires `hx-get /book/times/?service=3&date=2026-10-22`.
4. **Django → Postgres.** The view loads the service, that weekday's `WeeklyHours`, and every active `Booking` row (appointments and closures) that overlaps the date's UTC span.
5. **Adapter → slot generator.** The local window becomes UTC instants, and `candidate_starts(...)` returns a list of UTC datetimes. No database access happens inside the generator.
6. **Template → Browser.** The fragment converts each start to shop time through `booking_date`, so every option reads "Thursday, October 22, 2026, 2:00pm" (US-04). HTMX swaps it into the page. A closed day says "Thursday is closed", any other day with no times gets its own empty state, and a server error shows an error fragment, not a blank list.
7. **Browser → Django.** Tapping a time opens a full confirm page, again showing weekday, date and "in 2 days".
8. **Browser → Django (POST).** `POST /book/confirm/` sends `service_id` and `starts_at` (UTC ISO), protected by CSRF.
9. **Django re-validates.** The view re-runs the generator and refuses a start that isn't a valid candidate: outside hours, past the horizon, in the past, or tampered with. This check is for *validity*. It is not relied on for *overlap*.
10. **Django → Postgres.** Inside `transaction.atomic()` the view runs `INSERT` into `booking` (`kind = appointment`), and Postgres evaluates the exclusion constraint against both appointments and closures.
11. **Success.** Commit, then redirect (post, redirect, get) to the confirmation page. A refresh can't double-submit.
12. **Conflict.** Postgres raises SQLSTATE `23P01`, which Django surfaces as `IntegrityError`. When two conflicting inserts run at the same instant, Postgres can instead abort one with a deadlock (`40P01`), because each is waiting on the other's uncommitted row. Integrity still holds. The aborted insert retries once, and by then the winner has committed, so the retry gets `23P01`. The race test hit this path in roughly 1 run in 4. Found Oct 26. The view rolls back and re-renders the times for that day, naming what happened: "2:00pm on Thursday, October 22 was just taken", or "Thursday, October 22 was just closed" if the conflicting row is a closure (US-03 negative).

### The hole this trace found, and the fix

The first draft kept closures in their own table. Then step 9 read the closure, step 10 inserted, and a barber closing the day between those two statements left an **active booking on a closed day**: the same check-then-insert race ADR 0002 rejected. Moving closures into the constrained table (ADR 0004) means the database refuses that insert, and step 12 handles it like any other conflict.

## 6 · Trace: US-01, the barber closes a day (short)

`POST /barber/close/` with a date → role check → refuse if the date is in the past in shop time (PRD §8.4) → `transaction.atomic()`:

1. `UPDATE booking SET status='cancelled', cancelled_at=now(), cancelled_by='barber' WHERE kind='appointment' AND status='active' AND` the row overlaps the date's UTC span.
2. `INSERT` a `closure` row spanning the date.

Then commit → "Thursday is closed. 3 appointments cancelled. The app doesn't text or email anyone." Zero cancelled gives "nothing was cancelled", not an error (US-01 negative). If either statement fails, neither happens (PRD §8.3).

**The race from this side.** If a client's booking is inserted after step 1 runs, step 2's insert conflicts with it. Postgres waits for the client's transaction, then raises `23P01` if it committed. The service retries the whole transaction once, which picks up and cancels the new booking. If the retry also fails, the barber sees "a booking just arrived, try again". If the day is already closed, the conflict is with the existing closure, and the barber sees "Thursday is already closed".

**Closing today.** The closure starts at the moment of closing, not at midnight, and only appointments that haven't ended yet are cancelled. Appointments earlier today already happened, and marking them cancelled would make the record false. A midnight closure would also collide with those still-active rows under the exclusion constraint. **[CONFIRM with the barber]** Added Oct 26.

US-02 then needs nothing new. The client's appointments page reads their appointments, and a cancelled one renders with its weekday struck through and `cancelled_at` shown.

## 7 · Open decisions

### D1 · Race between booking and closing a day: **decided, ADR 0004**

Closures are rows in `Booking`, covered by the exclusion constraint. The rejected options were an advisory lock per date (correct only if every write path remembers to take it, which is application-level discipline) and accepting the race (the failure is the exact one the product exists to prevent).

### D2 · Host: **decided, ADR 0006**

Heroku, paid for by the GitHub Student Pack credit. One web process (gunicorn) plus the smallest Heroku Postgres plan, with migrations run in the release phase. Railway (costs money, no ceiling by default) and Render's free tier (its Postgres expires after 30 days) were rejected. The cost: the cheapest app tier sleeps when idle, so the first visit after a quiet spell is slow.

## 8 · Gaps this design found in the PRD

All four are now in the PRD.

1. **Booking horizon.** PRD §8.11, one calendar month. Confirmed with the barber.
2. **Minimum notice.** PRD §8.12, none **[CONFIRM]**.
3. **Slot step and one window per day.** PRD §8.13 (15 minutes, **[CONFIRM]**) and §8.14 (one window, confirmed with the barber).
4. **Success measure 1 vs the slice.** Measure 1 used to need client self-cancel (US-07, outside the slice). It now ends with the barber closing the day instead, which matches the slice demo.

## 9 · Dependencies

Per CLAUDE.md, each one says what it is for and what it replaces.

| Dependency | For | Replaces |
|---|---|---|
| Django 5.2 (LTS) | The whole web layer, ORM, auth, migrations | Writing those by hand |
| `django.contrib.postgres` (ships with Django) | `ExclusionConstraint`, range functions | Raw SQL migrations |
| psycopg 3 | Postgres driver | Django's default SQLite driver |
| htmx (one static JS file, vendored, no npm) | Swapping the times fragment | A JS framework, or a full reload per change |
| pytest, pytest-django | Test runner and DB fixtures | Django's unittest runner |
| gunicorn | Production web server | `runserver`, which isn't for production |
| WhiteNoise | Serving CSS and htmx from the app process | A separate static host or CDN |

Heroku's `DATABASE_URL` is parsed with the standard library (`urllib.parse`) rather than adding `dj-database-url`.

## 10 · Testing strategy

- **Slot generator.** Plain unit tests with no database: the fade-at-5:30 case, adjacent bookings, a closure covering the day, `not_before`, and a non-zero buffer so the parameter is exercised before US-09 depends on it.
- **Adapter.** Nov 1 2026 against Oct 31, in `SHOP_TIMEZONE`.
- **Double booking (success measure 4).** Two threads with separate connections confirm the same slot. This needs `@pytest.mark.django_db(transaction=True)`, because the default wraps each test in one transaction and would hide the race. The test holds both threads right after their validity check, so both have seen the slot as free before either inserts. Expect exactly one row and one refusal, whichever of `23P01` or `40P01` Postgres raises.
- **Close-day race (ADR 0004).** One thread books while another closes the same day. Expect no active appointment on the closed day either way.
- **No bare times (success measure 3).** Render every booking list and fail on any time not preceded by a weekday and full date.
- Tests run against real Postgres, never SQLite, because the constraint is the thing under test.

## 11 · What this stack costs

The full record is ADR 0003. The short version:

- **Postgres everywhere, including locally.** I need Postgres running on my machine (Postgres.app or Docker) from day one, and in CI. SQLite would be zero setup, but the constraint can't exist there.
- **Server rendering.** Every interaction is a round trip, so it is slower on a bad phone connection than a client-side app would be.
- **HTMX.** Behaviour lives in HTML attributes, which is harder to unit test, and it is less common than React if I need help.
- **Django's weight.** Far more framework than five stories need. The ORM hides SQL, so the constraint and the close-day update need checking with `sqlmigrate` and query logging, not trust.
