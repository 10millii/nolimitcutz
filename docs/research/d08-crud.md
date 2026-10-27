# D08 · What's hardest about CRUD?

**The thing:** Services (the barber's list of cuts, each with a name, length and price)

**Note on how this was built:** the Services CRUD flow already existed. It was built during my capstone work on Oct 22–26 (US-05). This week I wrote the checks and tried to break it.

**Where the data lives:** PostgreSQL. Chosen in ADR 0002, because the double-booking guard needs a Postgres exclusion constraint.

## 1 · What each verb should mean for my user

Written before trying anything.

- **Create:** the barber adds a service: title, price (USD), and duration (in minutes); price cannot be negative and duration must be in 15-minute increments.
- **Read:** the barber sees all active and inactive services with pricing and duration; a client sees only available bookable services.
- **Update:** the barber changes the duration of an existing service (e.g., updating a cut from 30 to 45 min); bookings already made keep their original duration slot.
- **Delete:** the barber removes a service; existing future bookings associated with that service remain active and honored on the schedule until the barber or client cancels it.

**Revised once, after comparing the lines with the code (before any check ran):**

- Update first said bookings keep their original duration *and price*. A booking stores no price and no screen shows one after booking, so that half couldn't pass or fail. Cut it rather than add a migration.
- Delete first said *"until manually rescheduled or cancelled"*. The app has no reschedule, so the line now names only what exists.
- Create's 15-minute rule and Read's "inactive services" were kept as written. Both described behaviour the code didn't have.

## 2 · Checks

One pass/fail check per line above, and the evidence that it passes.

| Verb | Check | Evidence |
|---|---|---|
| Create | Barber adds a service with title, price and length; a negative price is refused; a length off the 15 minute step (5, 20, 50, 485) is refused; 15, 60 and 480 are accepted | **Failed first:** 20 and 50 minutes were accepted. Fixed in `ServiceForm`. Now passing |
| Read | Barber's services page lists active services and, under "Removed", inactive ones with length and price; the client's booking page lists only active services | **Failed first:** a removed service vanished from the barber's page too. Fixed with a Removed section. Client side passed with no change |
| Update | Barber changes a cut from 30 to 45 min; a booking already made keeps its 30 minute slot | Passed with no change: `Booking.ends_at` is saved at booking time (architecture §3) |
| Delete | Barber removes a service; the client's future booking on it stays active and is still listed in their appointments; the service is gone from the booking page | Passed with no change: removing turns a service off rather than deleting it |

Checks: `tests/test_services_crud.py`, 13 cases. Run before any code change: **4 failed, 9 passed**. After the two fixes: **13 passed**, full suite 133 passed. (Two more cases were added later for the §3 fixes, so the file now has 15.)

Notes from building against the checks:

- Two of the agent's first checks failed for the wrong reason. One expected "Cut" on the appointments page, which writes it as "cut". The other loaded the booking page with no hours set, which shows its empty state and lists no services. The agent spotted and fixed both itself. Lesson: a red check isn't evidence until you know *why* it's red.
- The 15 minute rule broke an older US-05 test that edited a cut to 40 minutes. The new rule changed what "valid" means, and old tests were still using the old meaning. The Removed section broke another that expected "No services yet." after a removal. Both tests were updated to match the new lines.
- The 15 minute rule is enforced in the form only. The database still allows 5 to 480 minutes, so a service added through Django admin or the shell could be 20 minutes.

## 3 · Trying to break it

Run on Oct 26 as throwaway probes through the real views (Django test client against Postgres), observing only. Nothing was fixed before recording.

| Verb | What I tried | What happened | Did I have to correct the agent? |
|---|---|---|---|
| Create | Add "Cut" twice | **Both saved.** Two services called Cut, and a client would see two identical names in the picker. My Create line doesn't say whether names must be unique | No |
| Create | A name that's only spaces | Refused: "Give it a name, like Cut." Django strips the spaces, so it counts as blank. Nothing saved | No |
| Create | Price `30.999` and `$30` | Both refused, nothing saved. "No more than 2 decimal places" / "Enter a number." Safe, but the wording is Django's default, not the app's voice | No |
| Create | Leave the length blank | Refused: "Enter the length in minutes, like 30." | No |
| Read | Client opens `/barber/services/` | 403: "This page is for a different kind of account. Nothing was changed." Only works because login exists (see §4) | No |
| Read | Client types a removed service's id into `/book/?service=` | Removed service not shown. The client gets the normal picker with active services only, and no message saying the one they linked to is gone | No |
| Update | Open the edit URL of a removed service (GET and POST) | 404: "The link may be old, or the item was removed." Nothing changed. That also means a removed service can't be edited | No |
| Update | Same service in two tabs. Tab A changes length 30→45, tab B (still showing 30) changes price 30→35 | **Tab A's change silently lost.** Final: 30 min, $35. Tab B sends back the old length with its price, and the last save wins. Neither tab warns | No |
| Update | Client on confirm page (says 2:00–2:30pm), barber changes length to 45, client presses Book | **Booked 2:00–2:45pm.** The client agreed to 30 minutes and got 45 without being asked. The booked page does show 2:45, so they could notice. If 45 min would run past close (tried at 5:30pm), it's refused with a clear "can't be booked any more" | No |
| Delete | Click Remove, then resubmit (back button / double click) | First: "Cut removed." Second: 404 "The link may be old, or the item was removed." Nothing broken, but the barber gets an error page for something that worked | No |
| Delete | Remove the only service, client opens the booking page | Empty state: "No services are offered yet. The barber hasn't added any services." Correct for a client, though "yet" is slightly off since there were services before | No |
| Delete | Client on confirm page, barber removes that service, client presses Book | Nothing booked (correct), but **silently redirected** to the booking page with no message. The client never learns why their Book did nothing. CLAUDE.md requires an error state on every screen, and this path has none | No |

**After recording:** the confirm-page Update and Delete problems were fixed. The confirm form now sends back the length the client saw, and a mismatch books nothing and says "A cut is now 45 minutes, not 30." A removed service now says "That service isn't offered any more. Nothing was booked for you." Both fixes have tests (`tests/test_services_crud.py`), and both tests failed against the unfixed code. The two-tab lost update was **not fixed** on purpose (it needs a version field and a migration) and is still open.

Pattern: every Create attempt that broke a rule was caught. The three real problems (U2, U3, D3) all need **two people or two tabs acting at once**. None shows up when one person uses the app carefully.

## 4 · Moments I wanted login (for D10)

1. **Authorization Gate (Role / Access Control):**
   - **Where it happens:** `Read` (`/barber/services/`).
   - **Why it matters:** A client attempting to access the barber's service management route receives a `403 Forbidden`. The authentication/session context enforces strict role segregation—preventing unauthenticated users or standard clients from viewing internal administrative tools or modifying service details.

2. **Concurrency & Identity Conflicts (Multi-tab / Multi-session Editing):**
   - **Where it happens:** `Update` (Editing the same service across multiple tabs or simultaneous barber sessions).
   - **Why it matters:** When two tabs/sessions edit the same service concurrently, the late-arriving request silently overwrites existing fields (e.g., Tab A updates length, Tab B updates price; Tab B's save overwrites Tab A's length update). Without identity/session-based locking or field versioning, data changes by the same or different authorized users are lost without feedback.

## 5 · The hardest verb, and why

**The Hardest Verb:** **Delete** (as documented in row 3 of the break test log under race conditions / mid-checkout behavior).

### Why It Is Hard

While **Create** and **Read** failures (such as blank fields or invalid formats) are easily caught by single-user checks, **Delete** introduces distributed state conflicts. Specifically, it requires managing downstream consequences when a service is removed while a client is actively completing a checkout flow on the confirmation page. Without server-side validation, the client is left stranded with no error state or feedback.
