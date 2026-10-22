# 02 · Product Requirements Document

**Product.** NOLIMITCUTZ
**Author.** Oumar Traore
**Status.** Draft v1, Oct 1 2026. Living document; revisions are committed, not abandoned.
**Sources.** `docs/01-concept-brief.md`, `docs/backlog.md`, `docs/research/interview-01.md`, `docs/research/interview-02.md`, `docs/decisions/0001` to `0005`

Items marked **[CONFIRM]** are defaults I chose because the evidence is silent. Change them if you disagree; do not leave them ambiguous.

---

## 1 · What this is

NOLIMITCUTZ is a booking app for one independent barber. It is built around the moment a booking stops being true: when the barber cancels, the affected client finds out without being chased, and every date the app shows is impossible to misread.

It is not a general scheduling product. It will not try to beat SimplyBook at booking. It will beat it at what happens after a booking exists.

## 2 · The problem, with evidence

The barber already has a booking tool (SimplyBook). Appointments are not his problem. Changes are.

| Claim | Who said it | Source |
|---|---|---|
| He cancels often, for class and fatigue, and messages each client by hand | The barber | Interview 02, Sep 16 |
| Some clients never see the message and turn up anyway | The barber | Interview 02 |
| Two clients arrived for the same slot because one misread a date and came seven days early | The barber | Interview 02 |
| A client waited ten minutes on a booked appointment and stopped going | Classmate (client) | Interview 01, Sep 10 |

## 3 · Users

**Primary: the barber.** One person, works alone, owns the account, controls availability. He cancels from his phone or a shop computer between clients, so each cancellation must be one action.

**Secondary: a returning client.** Wants to see what is open and claim a slot in under a minute. Checks their appointment page to confirm when and whether it is still on.

There are exactly two roles: `barber` and `client`. There is one barber account, created by seed data. Clients self-register.

## 4 · The job

> When something comes up and I have to cancel a day, I want everyone affected to actually know without me chasing them, so nobody shows up to a closed shop or the wrong slot.

## 5 · Success measures

The product worked if, on Dec 11, all of these are true:

1. **The loop runs end to end on the live URL.** A stranger registers, books a valid slot against the seeded barber, and sees it listed. The barber closes that day, the stranger sees the booking as cancelled, and that day offers no times. (Adapted from the concept brief's definition of done. The original had the client cancel their own booking, which is US-07 and outside the slice. Changed Oct 20.)
2. **One-action cancellation.** The barber cancels a day with 3 bookings in one submit, not three. All 3 show as cancelled to their clients on the next page load.
3. **No bare times.** Zero screens show a booking time without its weekday and calendar date. Checked by a test that scans rendered booking lists.
4. **No double booking.** A test that fires two simultaneous confirmations for one slot results in exactly one booking and one refusal.
5. **Slot generation is correct.** Pytest suite for the slot function passes, including the 45-minute-fade-at-5:30pm case and the Nov 1 DST day.
6. **Barber validation (the real-world test).** I show the barber the working MVP demo and ask whether he would use it for his next cancellation. Recorded in `docs/research/interview-03.md`. Not pass/fail for the grade, but the honest answer to whether the product matters.

## 6 · Scope

### In scope: the MVP slice

US-05, US-03, US-04, US-01, US-02, in that build order. Acceptance criteria live in `docs/backlog.md` and are binding; section 8 tightens the places they leave room for misreading.

### Also in scope, after the slice is green

US-06, US-07, US-08 (Should). US-09 (Should) only after US-03 is stable.

### Could

US-10 (recurring unavailability). Built only if everything above is done. Blocking days by hand already solves the need.

### Non-goals

Each says what the refusal protects.

| Non-goal | Protects |
|---|---|
| **Payments.** No provider, no webhooks, no refunds. | Time. A large failure surface that proves nothing the project needs. He settles in the chair already. |
| **Sending SMS or email.** The app never sends a message. | Scope. Delivery is too much for one semester. US-06 shows the barber who has not seen a cancellation so he sends it himself. **Revisit trigger:** if the seen indicator shows clients do not open the app, email becomes Must. |
| **Double booking as a user-facing feature.** | Honesty. No user reported it. It is an integrity constraint (ADR 0002), not a story. |
| **Multiple barbers, shop entity, search.** | One honest scope. The code should not make a second barber impossible, but it does not support one. |
| **Waitlists.** | Evidence. I do not know what a client does when nothing is open. |
| **Reviews, loyalty points, photo galleries.** | Focus. None is needed for a haircut to happen. |
| **Importing from or syncing with SimplyBook.** | Scope. Whether he would leave SimplyBook is unanswered (see section 10). The app stands alone. |

## 7 · Requirements by story

| ID | Story | Band | Slice |
|---|---|---|---|
| US-05 | Barber publishes weekly hours and a service list | Must | Yes |
| US-03 | Client sees only start times that fit the service | Must | Yes |
| US-04 | Weekday and date unmistakable everywhere | Must | Yes |
| US-01 | Barber blocks a day and cancels everything in it | Must | Yes |
| US-02 | Client sees their cancellation without being told | Must | Yes |
| US-06 | Barber sees who has seen a cancellation | Should | No |
| US-07 | Cancel a single appointment | Should | No |
| US-08 | Upcoming appointments list per role | Should | No |
| US-09 | Buffer between appointments | Should | No |
| US-10 | Recurring unavailability | Could | No |

Acceptance criteria: see `docs/backlog.md`. They are copied there once and not duplicated here, so they cannot drift.

## 8 · Decisions the stories left open

The backlog says what should happen. These rules say how, so a literal reader cannot guess.

1. **Two different time mechanisms, never merged.**
   - *Fit-to-close (US-03, Must):* a start time is offered only if start + service duration ≤ end of that day's working window. 45-minute fade, 6pm close: 5:00pm offered, 5:30pm not.
   - *Between-appointment buffer (US-09, Should):* a gap of N minutes after each booking before the next may start. Default N = 0. The slot function takes the buffer as a parameter from the start, but it is fixed at 0, with no setting or UI, until US-09 is built (ADR 0005).
2. **Cancelled bookings are kept, not deleted.** A booking has a status of `active` or `cancelled`, plus `cancelled_at` and `cancelled_by` (`barber` or `client`). Cancelled bookings never block a slot.
3. **Blocking a day.** Marking a day unavailable (a) sets every `active` booking on that date to `cancelled` with `cancelled_by = barber`, (b) creates an unavailability record spanning that date, in one database transaction. The record is covered by the same exclusion constraint as bookings, so a booking can't land on a closed day (ADR 0004). If either part fails, neither happens.
4. **Past days cannot be blocked.** Attempting it is refused with a message. **[CONFIRM]**
5. **"Seen" (US-06) is defined precisely.** A client has *seen* a cancellation when they load their appointments page at a time later than `cancelled_at`. Not "read", not "acknowledged". The barber UI says "opened the app", not "read your message".
6. **Dates are always shown as weekday + full date.** Example: "Thursday, October 8, 2026". Never "10/8" or a bare time. Confirmation additionally shows days away, counted in whole calendar days in the shop's timezone ("in 2 days", "tomorrow", "today").
7. **Timezone.** All timestamps stored in UTC. Display and day boundaries use one shop timezone, stored as a single setting: US Eastern, `America/New_York`. Confirmed with the barber, Oct 22.
8. **Authorization.** A client can see and cancel only their own bookings. Only the barber role can set hours, services, and block days. Any other attempt is refused and changes nothing.
9. **Booking conflicts** are decided by the database exclusion constraint (ADR 0002). On conflict the user sees which time was taken and is returned to a refreshed list.
10. **Empty states are required, not optional.** Every list (appointments, times, services, cancellations) shows a plain-language message when empty.
11. **Booking horizon.** Clients can book up to one calendar month ahead, counted in shop-local days (on Oct 22, the last bookable day is Nov 22). Confirmed with the barber, Oct 22: "a month in advance".
12. **Minimum notice.** Any start time later than now can be booked. No lead time. **[CONFIRM]**
13. **Slot step.** Candidate start times fall every 15 minutes from the opening of the working window. **[CONFIRM]**
14. **One working window per day.** No split shifts or lunch break. Confirmed with the barber, Oct 22: he doesn't take one.

Items 11–14 were added Oct 20, found while drafting the architecture (`docs/03-architecture.md` §8).

## 9 · Non-functional requirements

- **Integrity:** no two `active` bookings overlap, enforced in Postgres.
- **Testing:** pytest covers slot generation (including DST) and the double-booking constraint directly.
- **Deployment:** live URL on a managed host with Postgres by Dec 11.
- **Usability:** a client can complete a booking in under one minute from the booking page. The barber can block a day in under 15 seconds. **[CONFIRM]**
- **Phone first:** every screen is usable at 375px width. Both users are plausibly on a phone.

## 10 · Open questions

Parked, not ignored. Each says what it would change.

1. **Would the barber leave SimplyBook?** If no, the product's reason to exist narrows. First question for interview 03.
2. **Do clients rebook the same weekday weekly?** If yes, the data model may need repeat bookings, and US-04 matters more.
3. **How do clients choose between services?** Neither interview covered it. The service list in US-05 is a guess.
4. **Will clients open the app at all?** The seen indicator (US-06) will answer this. If they do not, email moves to Must.
5. **Barber-side evidence is one interview.** Every barber claim rests on a single conversation. Interview 03 should confirm cancellation frequency and method.

## 11 · Build order

US-05 → US-03 → US-04 → US-01 → US-02. Each is merged only when its acceptance criteria, including the negative case, pass as tests.
