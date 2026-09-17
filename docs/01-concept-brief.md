# 01 · Concept Brief

**Gate.** CP-M1
**Product.** NOLIMITCUTZ
**Author.** Oumar Traore
**Date.** September 2026

---

## 1 · Pitch

A booking tool for a single independent barber who already has one, built around the thing his current tool leaves him doing by hand: telling people when their appointment stops being true.

## 2 · The problem

He is not unscheduled. He used to run bookings through Instagram DMs and now pays for SimplyBook. The tool holds appointments fine. What it does not do is handle the moment an appointment changes. He cancels often, for class or fatigue, and cancelling means messaging each affected client himself. Some do not see the message and turn up anyway. One client booked the same weekday and time a week out, misread the date on the booking page, and arrived seven days early to a slot that belonged to someone else. Every one of those is a failure after the booking exists, and each one costs him either a wasted trip for a client or an awkward conversation in the shop. Existing salon platforms are built for multi chair shops with front desk staff, and the one he actually uses still leaves him chasing people by hand. Open question for interview 03: whether he would drop a tool he already pays for. I have no evidence either way.

## 3 · Who it is for

The primary user is one barber operating alone, who owns the account and controls availability. The secondary user is a returning client who wants to see what is open and claim a slot in under a minute.

## 4 · The job it does

> When something comes up and I have to cancel a day, I want everyone affected to actually know without me chasing them, so nobody shows up to a closed shop or the wrong slot.

The situation clause is the part that generalises: plans change, and I have to make sure the people who were counting on me find out.

## 5 · The core loop

1. The barber signs in and defines working hours for the week, plus the services he offers with a duration and a price.
2. A client signs in, picks a service, and sees only the start times that can actually fit that service inside the barber's remaining open time.
3. The client confirms. The booking is created, the slot disappears for everyone else, and both parties see it on their own page.
4. Either party can cancel, which returns the time to the open pool.

If that loop runs, is covered by tests, and is deployed at a live URL, the product is done. Everything below is in service of that sentence.

## 6 · MVP scope

### Must

- Account creation and sign in, with a barber role and a client role
- Barber management of weekly availability windows
- Barber management of a service list, each with a name, a duration in minutes, and a price
- Slot generation that subtracts existing bookings and respects service duration plus a buffer against the end of the working window
- Booking creation with a database level guarantee against double booking
- Cancellation by either party
- A list of upcoming appointments for each role
- Deployment to a live host with a running test suite

### Won't (this semester)

These are deliberate cuts, not omissions.

- **Payments.** Card processing means a payment provider, webhook handling, and a refund path on cancellation. It is a large failure surface that demonstrates nothing the rubric asks for. Bookings are settled in the chair, as they already are.
- **SMS and email notifications.** I was wrong about why I cut notifications. I assumed an in-app list was good enough, but the barber's problem is that people don't see his messages, so a page they never open is worse than a text. Building sending is still too much to take on this semester, so instead the app shows him who has and hasn't seen a cancellation, and he sends the message himself. What would change my mind is finding out clients don't check the app at all. Then I'd add an email reminder. Evidence in `docs/research/interview-02.md`.
- **Multiple barbers and shop discovery.** A second barber makes slot generation a per barber query and adds a shop entity, a search page, and a barber selection step. It is more surface for the same core logic. The architecture will not make a second barber impossible later, but the MVP assumes one.
- **Recurring appointments, waitlists, reviews, loyalty points, and photo galleries.** Each is a feature in its own right and none of them is required for a client to get a haircut.

## 7 · Stack

Django with PostgreSQL, server rendered templates with HTMX for the interactive parts of the booking page, pytest for tests, and a managed platform host with a Postgres add on for deployment.

The reasoning:

- **Django over a separate API and single page frontend.** A React client plus a REST backend doubles the codebase, the deployment target, and the number of places state can go wrong, in exchange for interactivity this product barely needs. One codebase is easier to direct an agent through and easier to defend at DD.
- **Django's built in auth.** Authentication is a graded feature in Lab 5 and a place where hand rolled code tends to be quietly wrong. Starting from a maintained implementation means my work is on roles and permissions rather than on password hashing.
- **PostgreSQL specifically.** The double booking guard depends on a database enforced exclusion constraint over a time range. Postgres supports range types and exclusion constraints natively. SQLite does not, and pushing the check into application code would make the race condition unfixable in principle.
- **Python.** It is the language I am working in this semester, which means my judgment about the agent's output is better here than it would be elsewhere.

Recorded in `docs/decisions/0001` and `docs/decisions/0002`.

## 8 · The hard parts, named early

- **Slot generation is the product.** Everything else is forms and lists. I intend to build it as a pure function that takes availability windows, existing bookings, a service duration, and a buffer, and returns candidate start times, so that it can be tested without touching the database.
- **Concurrent booking of the same slot.** Two clients confirming the same time at the same moment is the edge case I plan to demo on purpose. Handling it with a database constraint rather than a check followed by an insert is the single most consequential architecture decision in the project.
- **Timezones and daylight saving.** All timestamps stored in UTC and converted at the boundary. The November 1 DST shift falls inside the build window and is a live test case, not a hypothetical.

## 9 · Definition of done for December 11

A stranger can visit the live URL, register as a client, book a valid slot against my seeded barber account, see it listed, cancel it, and see the time return to the open pool. The test suite runs green and covers slot generation and the double booking constraint directly.
