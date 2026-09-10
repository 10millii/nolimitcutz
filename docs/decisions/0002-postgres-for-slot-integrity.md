# 0002 · PostgreSQL, chosen for the double booking guard

**Date.** 2026-09-10
**Status.** Decided

**Context.** Two clients can confirm the same slot at the same moment. Checking for a conflict and then inserting leaves a window between the two statements where both requests pass the check. SQLite is the easier local default.

**Decision.** PostgreSQL, with an exclusion constraint over a time range so the database itself refuses the second overlapping booking.

**Why not the alternative.** SQLite has no range types or exclusion constraints, so the guard would have to live in application code, where the race condition is unfixable in principle rather than merely unfixed. This is the edge case I intend to demonstrate deliberately in December, so it needs to actually hold.

**What would change my mind.** Nothing I can foresee. If the constraint proves impossible to express, the fallback is serialisable transactions with retry, which is more code and harder to explain.
