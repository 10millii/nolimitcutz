# D11 · Hand-in pack

Raw material for the Discovery Log. Not part of the log itself.

## Part 1 · The feature

**US-03, See and book a time that actually fits.** It's the story that has changed most. It was built in `1f18f60`, then the confirm page was reworked by US-04 (dates), US-01 (closed days) and D08 (length changed, service removed). It sits on `views.py`, the file changed most in the repo.

Acceptance criteria, copied from `docs/backlog.md`:

- Given the barber works until 6pm and a fade takes 45 minutes, when a client picks a fade, then 5:30pm is not offered and 5:00pm is.
- Given another client already holds 2:00pm, when a client views that day, then 2:00pm is not offered.
- Negative: given a client picks a time that was taken while they were still choosing, when they confirm, then the booking is refused with a message naming the conflict, and they are returned to a refreshed list of times.

## Part 2 · Tests from the criteria

**Setup:** none needed. The project already had pytest + pytest-django (135 tests). Nothing was installed.

**Before the run:** Postgres wouldn't start. A stale `postmaster.pid` lock file pointed at PID 1011, which now belonged to the Weather app. I removed the lock and restarted Postgres, and all 135 existing tests passed.

**File:** `tests/test_d11_us03_criteria.py`. One test per criterion, written from the criteria and the page's interface only (URLs, form fields, how a time is linked). I didn't read the slot or confirm code first. Each test also checks a neighbouring time *is* offered, so a page that offers nothing can't pass.

```
tests/test_d11_us03_criteria.py::test_a_fade_that_would_run_past_closing_is_not_offered PASSED
tests/test_d11_us03_criteria.py::test_a_time_another_client_holds_is_not_offered PASSED
tests/test_d11_us03_criteria.py::test_confirming_a_time_taken_meanwhile_is_refused_and_shows_fresh_times PASSED
3 passed in 0.98s
```

### Reading each test

| Test | Covers criterion? | What it actually checks | Still passes if broken? |
|---|---|---|---|
| `test_a_fade_that_would_run_past_closing_is_not_offered` | Yes (1) | A 45-min fade at 5:30pm is dropped before the 6:00pm close, while 5:00pm stays offered. | No. B1 broke it. |
| `test_a_time_another_client_holds_is_not_offered` | Yes (2) | Once Kay holds 2:00pm, 2:00pm disappears from the offered list while 1:30pm stays. | No. B2 broke it. |
| `test_confirming_a_time_taken_meanwhile_is_refused_and_shows_fresh_times` | Partially (3, misses the race) | Books Kay's slot before Dre presses Book. Dre gets turned away by the ordinary "is this time still open?" check and never hits the database constraint. | **Yes, for B3 and B5.** See below. |

### Breaking it on purpose

Each break was one edit, run, then `git restore src`.

| Break | What I changed | New tests | Full suite (138) |
|---|---|---|---|
| B1 | `slots.py`: `while s < window_end` (starts may run past closing) | 1 failed | 5 failed |
| B2 | `slots.py`: `blocked = []` (ignore existing bookings) | 2 failed | 11 failed |
| B3 | `views.py`: race-loss notice says "Something went wrong." instead of naming the time | **3 passed** | **138 passed** |
| B4 | `views.py`: "can't be booked any more" notice stops naming the time | 1 failed | 2 failed |
| B5 | `schedule.py`: `book_appointment` skips its validity re-check before inserting | **3 passed** | 8 failed |

**The test that passes when the feature is broken: criterion 3.** It's supposed to cover two people booking 2:00pm at the same moment, but the test creates Kay's booking before Dre submits the form. Dre hits the standard availability check and never reaches the database constraint.

When I changed the message for losing a real race to "Something went wrong." (B3), my 3 tests passed and so did the other 135. Nothing in the project checks what a client is told when they lose a real race.

*Detail behind it:* the availability check is `book_appointment` re-running the slot function before it inserts (`schedule.py:116`). Losing there gives the generic "can't be booked any more" message. Only a real race reaches the exclusion constraint and the "was just booked by someone else" message. The concurrency tests in `test_double_booking.py` check that exactly one booking wins, not what the loser is told.

### Commit

| Commit | What |
|---|---|
| `20875d6` | Add US-03 acceptance criteria tests |

**Commit message:** dictated.

## Part 3 · Cleanup with tests running

**What bothers me:** the `confirm` view (`views.py:122-161`). One function handles the GET page and four separate booking refusals (service removed, length changed, slot taken/day closed, slot no longer valid), with each refusal building its own message tuple inline. Pulling the POST path into its own function and grouping the refusal messages together, like `_gone_notice` already does, cleans up the biggest mess near US-03.

Full suite (138 tests) after every step:

| Step | What changed | Tests after |
|---|---|---|
| 1 | "Service removed" and "length changed" messages moved out of the view into `_removed_notice()` and `_length_changed_notice(service, seen)`, next to `_gone_notice` | 138 passed |
| 2 | "Just booked by someone else" and "day just closed" messages moved into `_taken_notice(starts_at)` and `_closed_notice(day)`. The four-line if/else became one line. | 138 passed |
| 3 | The POST path (length check, book, three refusals) moved into its own function, `_confirm_post` | 138 passed |
| 4 | `confirm` hands POST off on its first line. `_confirm_post` now reads its own form fields and owns the "service removed" check, which only ever applied to POST. `confirm` is GET only. | 138 passed |

**Commit:** `1547920` Split POST handling and refusal helpers out of confirm view (message dictated).

After: `confirm` is 10 lines and only shows the page. `_confirm_post` reads top to bottom as the order of refusals. All five refusal messages sit together as `_…_notice` helpers.

## Part 4 · What got through

**What I did:** ran the app after the cleanup. As the barber, set Monday and Tuesday hours, 10:00am to 4:30pm. Two clients, one in a private window, both opened Shape Up at 10:00am on Tuesday Nov 17. Client 1 pressed Book, then client 2 pressed Book 2 seconds later.

What happened:
- Client 1: "Booked", Tuesday, November 17, 2026, 10:00am to 10:30am, "tomorrow". Correct in shop time (it was Monday 9:31pm Eastern), even though my laptop clock was on CET, where it was already Tuesday.
- Client 2: server log `409 Conflict`. Page "Pick another time" with "10:00am on Tuesday, November 17, 2026 can't be booked any more", then a refreshed list of 23 times starting at 10:30am. Both 10:00 and 10:15 are gone, since 10:15 would overlap the booking.
- Only one booking in the database.

*[Screenshot: the two windows side by side]*

**Did anything break that the tests didn't catch?** No. When I tested the live flow in two separate windows (normal + private), the first tab booked 10:00am cleanly, and the second tab got refused with the "10:00am on Tuesday, November 17, 2026 can't be booked any more" banner and a refreshed list of open times. Everything behaved properly after the cleanup.

*[Screenshot 2026-11-17 at 3.31.21 AM.jpg]*

**Anything changed that no test could have caught?** Yes: moving the "just booked by someone else" message in Step 2. Because my two clicks in the browser were a couple of seconds apart, the second tab hit the standard availability check ("can't be booked any more"), not the database race constraint. No test currently triggers a same-instant race, so if Step 2 had dropped the time or swapped the text, all 138 tests would still pass. Only reading the code and git diff covers that move.

**One more test to write:** A real race test where the second client passes the initial availability check, another booking saves right before the second client's insert, and the database constraint refuses it. The test should assert that the client gets the "…was just booked by someone else" message with the exact time they lost.
