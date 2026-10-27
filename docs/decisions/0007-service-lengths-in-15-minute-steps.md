# 0007 · Service lengths come in 15 minute steps

**Date.** 2026-10-26
**Status.** Decided. Adds a rule the PRD didn't have. Found during D08.

**Context.** Service lengths could be anything from 5 to 480 minutes. PRD §8.13 sets a 15 minute step for booking start times, but says nothing about how long a service can be.

**Decision.** Enforce a 15 minute step on every service length, both when a service is added and when it's edited. Lengths must be multiples of 15 between 15 and 480 (15, 30, 45, 60 and so on).

**Consequences.**
- `ServiceForm` in `forms.py` now rejects lengths like 20 or 50 minutes, with "Use 15 minute steps, like 30, 45 or 60."
- Service lengths line up with start times and with the blocks the schedule shows.
- The rule is enforced in the form only. The database check constraint still allows 5 to 480, so a service created through Django admin or the shell can bypass it. Moving the rule into the constraint needs a migration and is left for later.
