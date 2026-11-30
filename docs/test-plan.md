# Test plan

**Gate.** CP-M4, due Sun Nov 29.

## Overview

- **Test suite:** 138 tests using pytest and pytest-django (all passing via `.venv/bin/pytest`).
- **Database:** Runs against real PostgreSQL 17 instead of SQLite, since our double-booking protection relies on a Postgres exclusion constraint.
- **Scope:** Covers our 5 MVP user stories (`docs/backlog.md`). Each story has 3 acceptance criteria (including one negative/edge case), and every single criterion has at least one automated test.

## 1. Acceptance Criteria & Test Coverage

All test files live in `tests/`.

### US-05: Publish working hours and services

- **Set hours:** When a barber sets Tuesday 10am–6pm, clients only see slots inside that window.
  - Tests: `test_us05_booking_page.py::test_tuesday_10_to_6_offers_times_only_inside_that_window`, `test_us05_hours.py::test_barber_sets_tuesday_10_to_6`
- **Add services:** When a barber adds a service with a name, duration, and price, clients can select it, and its length dictates which time slots fit.
  - Tests: `test_demo_loop.py::test_the_whole_loop`, `test_us05_services.py::test_barber_adds_a_service_with_name_duration_and_price`, `test_us05_booking_page.py::test_only_active_services_are_offered`, `test_slots.py::test_fade_fits_at_5pm_but_not_5_30_with_a_6pm_close`
- **Negative — No hours set:** If no hours are published, the booking page clearly states that no times are available rather than showing an error or blank grid.
  - Test: `test_us05_booking_page.py::test_no_hours_shows_a_message_not_an_error`

### US-03: See and book a time that actually fits

- **Respect closing time:** If a barber closes at 6pm and a fade takes 45 minutes, 5:00pm is offered, but 5:30pm is not.
  - Tests: `test_d11_us03_criteria.py::test_a_fade_that_would_run_past_closing_is_not_offered`, `test_us03_booking.py::test_fade_offers_5pm_but_not_5_30_with_a_6pm_close`, `test_slots.py::test_fade_fits_at_5pm_but_not_5_30_with_a_6pm_close`
- **Hide taken slots:** If another client already booked 2:00pm, 2:00pm isn't shown.
  - Tests: `test_d11_us03_criteria.py::test_a_time_another_client_holds_is_not_offered`, `test_us03_booking.py::test_time_held_by_another_client_is_not_offered`, `test_slots.py::test_held_2pm_is_not_offered`
- **Negative — Slot sniped mid-booking:** If someone else grabs a slot while a client is confirming, the booking is rejected with a message naming the conflict, and the client gets updated times. (Partially covered, see Section 4.)
  - Tests: `test_d11_us03_criteria.py::test_confirming_a_time_taken_meanwhile_is_refused_and_shows_fresh_times`, `test_us03_booking.py::test_slot_taken_while_choosing_is_refused_by_name_with_a_fresh_list`, `test_double_booking.py::test_two_simultaneous_confirmations_give_one_booking_and_one_refusal`

### US-04: Clear dates on booking and confirmation

- **No bare times:** Every listed slot shows the weekday and calendar date, never just a clock time.
  - Tests: `test_us04_dates.py::test_times_listed_for_booking_show_weekday_and_date`, `test_us03_booking.py::test_every_offered_time_carries_weekday_and_date`, `test_us04_dates.py::test_no_booking_screen_shows_a_bare_time`
- **Detailed confirmation:** The confirmation screen displays the weekday, full date, and how many days away the appointment is.
  - Tests: `test_us04_dates.py::test_confirmation_states_weekday_full_date_and_days_away`, `test_us04_dates.py::test_days_away_counts_shop_calendar_days`
- **Negative — Multi-week clarity:** Bookings at the same weekday and time across different weeks are clearly distinguished by date in the appointments list.
  - Test: `test_us04_dates.py::test_same_weekday_and_time_in_two_weeks_are_told_apart_by_date`

### US-01: Block off a day and cancel its bookings

- **Bulk cancellation:** Marking Thursday unavailable cancels all three existing bookings on that day and removes all open slots.
  - Tests: `test_us01_close_day.py::test_closing_thursday_cancels_all_three_and_offers_no_times`, `test_us01_close_day.py::test_one_submit_cancels_three_and_each_client_sees_it`
- **Block new bookings:** Clients see zero available start times on a closed day.
  - Tests: `test_us01_close_day.py::test_client_booking_page_offers_nothing_on_a_closed_day`, `test_double_booking.py::test_closed_day_offers_nothing_to_book`
- **Negative — Closing an empty day:** Blocking off a day with zero bookings works cleanly and reports that nothing was cancelled.
  - Test: `test_us01_close_day.py::test_closing_a_day_with_no_bookings_succeeds_and_says_nothing_was_cancelled`

### US-02: Clients see their own cancellations automatically

- **Show cancellation details:** A booking on a closed day shows up as cancelled along with the date it was cancelled.
  - Test: `test_us02_client_sees_cancellation.py::test_booking_on_a_closed_day_shows_as_cancelled_with_the_date_it_was_cancelled`
- **Keep upcoming list clean:** Cancelled bookings do not show up as active in the upcoming list.
  - Test: `test_us02_client_sees_cancellation.py::test_cancelled_booking_is_not_in_the_upcoming_list`
- **Negative — No bookings yet:** If a client has zero bookings, they see a clean empty state rather than a blank screen or crash.
  - Test: `test_us02_client_sees_cancellation.py::test_no_bookings_at_all_shows_an_empty_state_not_an_error`

## 2. The Most Critical Flow

The core value of this app is preventing double-bookings and stopping clients from showing up on closed days. I tested this three ways:

- **End-to-end HTTP loop** (`test_demo_loop.py::test_the_whole_loop`): Simulates the full MVP demo. The barber sets hours, a new user signs up and books, the barber closes the day, and the user sees the cancellation.
- **Database concurrency** (`test_double_booking.py`): Fires two booking requests in separate threads at the exact same instant to verify that Postgres blocks the overlap.
- **Race conditions on closure** (`test_us01_close_day.py::test_booking_and_closing_at_the_same_moment_never_leaves_an_active_booking_on_a_closed_day`): Ensures a client booking at the exact moment a barber closes a day never results in an active appointment.

## 3. Proof the Tests Actually Catch Bugs

To make sure the suite isn't just passing blindly, I verified that tests fail when code breaks:

- **Intentional breakages (D11, Nov 16):** I deliberately broke US-03 five different ways (and reverted each with `git restore`). Allowing bookings past closing broke 5 tests, ignoring existing bookings broke 11, skipping the final availability check broke 8, and hiding the time from error messages broke 2. (`docs/research/d11-handin.md`)
- **Test-first bug fixes (D08, Oct 26):** When fixing issues where a service's duration changed or a service was deleted mid-booking, I wrote the failing tests first before implementing the fixes. (`docs/research/d08-crud.md`)

## 4. What I Chose Not to Cover (and Why)

- **Exact error wording during a true simultaneous race:** In D11, changing the simultaneous-conflict message to a generic "Something went wrong" still passed all 138 tests. `test_double_booking.py` verifies that only one booking succeeds, and my US-03 test checks the message when a slot is taken before the final submit, not during a split-second database collision. **Next step:** write a test that pauses right after the availability check, inserts a competing booking, and asserts the specific error message.
- **Frontend htmx day-picker JS:** The test suite is server-side only, and adding Playwright or Selenium just to test one JS error banner isn't worth the overhead. Since every day and time works as a standard HTML link without JS, the server-side tests still cover the core navigation. I'll check the JS error banner manually.
- **Mobile screen layout:** Visual styling can't be verified with pytest, so I will inspect it by hand on a real phone against the prototype.
- **Simultaneous service edits in two tabs:** A known limitation from D08 where the last save wins. Fixing it requires database versioning, and since only one barber uses this view, it's low priority. Writing a test now would just lock in bad behavior.
- **Holiday API command (`manage.py holidays`):** Outside the MVP slice, and hitting the real Calendarific API in tests would burn through our 500-request monthly quota.
- **Production deployment settings:** Not needed for this milestone. I'll run `manage.py check --deploy` before the Dec 11 live launch to catch `DEBUG`, secret key, and allowed-host settings.
- **Future stories (US-06 to US-10):** Not built yet. Buffer time logic exists in `test_slots.py` (ADR 0005), though it isn't exposed in the UI yet.
