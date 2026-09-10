# CLAUDE.md

## What this is

NOLIMITCUTZ, a booking site for one independent barber. Solo capstone for IST300, built between September and December 2026. The whole product is one loop: the barber publishes working hours and a service list, a client books a slot that actually fits, both sides see it, either side can cancel.

## Who uses it

- **The barber.** Desktop or phone, between clients, not patient. Sets availability weekly, checks who is coming today.
- **The client.** Phone, in a hurry, wants to see open times and book in under a minute without creating a relationship with the software.

## Scope rules

The MVP is deliberately small. These are cut for the semester and should not be added without me asking: payments, SMS or email notifications, multiple barbers, shop discovery or search, recurring appointments, waitlists, reviews, loyalty points, photo galleries.

If a request I make would pull one of these in, say so before building it.

## Conventions

- Requirements live in `docs/02-prd.md` and stories in `docs/backlog.md`. If a request of mine contradicts either, tell me rather than guessing which one wins.
- Slot generation must stay a pure function: availability windows plus existing bookings plus service duration plus buffer, returning candidate start times. No database access inside it. It has to be testable in isolation.
- Double booking is prevented at the database level with a Postgres exclusion constraint, not by a check followed by an insert in application code. Do not replace this with an application level check.
- All timestamps stored in UTC. Convert at the edges only.
- Every screen needs an empty state and an error state.
- Do not add a dependency without telling me what it is for and what it replaces.
- Explain trade-offs rather than picking silently. When a decision could reasonably have gone the other way, remind me to write it up in `docs/decisions/`.

## Stack

Django, PostgreSQL, server rendered templates with HTMX for the booking page, pytest for tests. No separate single page frontend.
