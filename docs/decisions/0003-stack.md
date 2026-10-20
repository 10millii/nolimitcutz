# 0003 · Stack: Django, PostgreSQL, server templates with HTMX, pytest

**Date.** 2026-10-20
**Status.** Decided. Refines 0001 (one codebase) and 0002 (Postgres) into the whole stack. The host is still open (architecture §7 D2).

**Context.** One developer, roughly five build weeks (Week 9 to Dec 11). The product is a handful of forms, one slot picker, and one concurrency guarantee that must hold at the database: no overlapping active bookings. [CONFIRM: list the D06 candidates you actually evaluated, and anything the Oct 8 group challenged.]

**Decision.** Django 5.2 LTS with server rendered templates, HTMX for the times fragment only, PostgreSQL with an exclusion constraint, and pytest against real Postgres. One web process on a managed host.

**Why not the alternative.** A React client over a REST API doubles the codebase and the deploy for interactivity the product barely needs (0001). SQLite has no exclusion constraints, so double booking would be guarded in application code, where the race can't be fixed (0002). A hosted document store such as Firebase could guard a slot with a transaction, but only by turning every possible slot into a stored document, which fights variable service lengths. Familiarity: [CONFIRM: say plainly whether you've used Django before. If so, it's a real criterion with five weeks, so name it as one.] What I give up: zero-setup local dev (Postgres must run locally and in CI), client-side speed on a bad connection, and the larger help ecosystem of React.

**What would change my mind.** If the times picker needs client state that HTMX fragments can't express without hand-written JS, I'd revisit HTMX, not Django. If no affordable host runs Postgres with a long-lived Python process through December, I'd revisit the host first and only then the database.
