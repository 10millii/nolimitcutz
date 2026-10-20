# 0005 · The slot function takes a buffer from day one, fixed at 0

**Date.** 2026-10-20
**Status.** Decided. Changes PRD §8.1.

**Context.** CLAUDE.md said slot generation takes a buffer. PRD §8.1 said no buffer exists anywhere in the code until US-09 (Should, outside the slice). The two contradicted each other.

**Decision.** `candidate_starts` takes `buffer: timedelta = 0` from the first commit, and the buffer is covered by unit tests. Nothing sets it: there is no setting, field or UI until US-09, so every caller passes 0.

**Why not the alternative.** Leaving it out until US-09 keeps the slice smaller by one parameter. But the buffer changes the core overlap rule, and adding it later would mean reopening the most heavily tested function in the project after its tests have settled. The cost is a parameter that does nothing in production for now, and a PRD rule I had to rewrite. When US-09 makes the buffer non-zero, the exclusion constraint has to include it as well (for example, by storing a blocked-until time). Otherwise the generator and the database disagree about overlap. That work belongs to US-09, not to this decision.

**What would change my mind.** If US-09 is dropped for the semester, the parameter should come out rather than linger unused.
