# 0004 · Closed days are rows in the booking table, covered by the same constraint

**Date.** 2026-10-20
**Status.** Decided. Extends 0002.

**Context.** Tracing a booking through the architecture showed a race. If closures live in their own table, a client's booking can check "is Thursday closed?", the barber can close Thursday and cancel its bookings, and then the client's insert lands as an active booking on a closed day. That is the same check-then-insert gap 0002 rejected, between two tables instead of one.

**Decision.** Closing a day cancels that day's active appointments, then inserts one `kind = closure` row spanning the whole shop-local day, all in one transaction. The exclusion constraint from 0002 then refuses any appointment that overlaps the closure. If the close conflicts with a booking that arrived mid-transaction, it retries once.

**Why not the alternative.** An advisory lock per date keeps the tables clean, but it is correct only if every write path remembers to take the lock. That is the application-level discipline 0002 rejected. Accepting the race costs nothing to build, but when it fires a client turns up to a closed shop, the exact failure this product exists to prevent. The price of this choice: `client` and `service` are empty for closure rows (guarded by a check constraint), and every appointment query must filter on `kind`.

**What would change my mind.** If the `kind` filter is forgotten often enough to cause real bugs, or if US-10 (recurring closures) needs a shape a single day-long row can't hold. Then I'd move closures to their own table and guard with an advisory lock, tested the same way.
