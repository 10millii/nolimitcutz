# Backlog

Stories with acceptance criteria and MoSCoW classification. Started Lab 3, Sep 17.

Each story carries its source. Where the source is the concept brief rather than a person, that is stated plainly, because a story with no evidence behind it is an assumption and should be labelled as one.

Evidence:

- `docs/research/interview-01.md` - client side. Waited ten minutes on a booked appointment, now cuts his own hair.
- `docs/research/interview-02.md` - barber side. Cancels routinely for school and fatigue, has to tell each person by hand, people show up anyway.

---

## US-01 · Block off time and cancel everything inside it

**Must**

As the barber, I want to close off a day or a block of time in one action, so I can cancel when school or tiredness gets in the way without messaging people one by one.

**Acceptance criteria**

- The barber can mark a date or a time range as unavailable in a single action.
- Every booking that falls inside that range is cancelled automatically.
- Cancelled times stop appearing as bookable to clients.
- The barber is shown which clients were affected.
- Blocking off a range with no bookings in it succeeds and says so.

**Source.** Interview 02: manual cancelling named as the biggest problem, driven by school days and tiredness.

---

## US-02 · Client sees their own cancellation

**Must**

As a client, I want to see that my appointment has been cancelled without being told, so I do not turn up to a closed shop.

**Acceptance criteria**

- A cancelled booking appears as cancelled on the client's own page.
- The client's upcoming list never shows a cancelled appointment as active.
- The barber can see whether the client has opened the page since the cancellation.

**Source.** Interview 02: people still show up and say they did not see the message.

---

## US-03 · Book a slot that actually fits

**Must**

As a client, I want to see only start times that can genuinely fit the service I picked, so I am not offered a time the barber cannot honour.

**Acceptance criteria**

- Only start times where the service duration plus buffer fits inside the barber's remaining open time are shown.
- A time already taken by another booking is never offered.
- Picking a shown time always produces a valid booking or a clear explanation of why not.

**Source.** Concept brief, section 5. Supported indirectly by interview 01, where the appointment existed but did not hold.

---

## US-04 · Buffer between appointments

**Must**

As the barber, I want a gap built in after each appointment, so one cut running long does not push every appointment behind it late.

**Acceptance criteria**

- Slot generation takes a buffer value in addition to service duration.
- Two bookings can never be adjacent with less than the buffer between them.
- Changing the buffer changes the slots offered, and is covered by a test.

**Source.** Interview 01: waited ten minutes on a booked appointment because the barber was behind the shop, and stopped going.

---

## US-05 · Publish working hours and services

**Must**

As the barber, I want to set my weekly hours and my service list once, so clients can book without asking me what is open.

**Acceptance criteria**

- The barber can define working hours per weekday.
- The barber can add a service with a name, a duration in minutes, and a price.
- Changes take effect on the slots offered immediately.
- With no hours set, the client side shows an empty state rather than an error.

**Source.** Concept brief, sections 1 and 5. No direct interview line.

---

## US-06 · Two people cannot take the same slot

**Must**

As the barber, I want the system to refuse a second booking on a time already taken, so I never have two people in the chair at once.

**Acceptance criteria**

- Two simultaneous confirmations for the same time result in one booking and one clear failure.
- The guard is enforced by the database, not by an application level check.
- A test demonstrates the race and its refusal.

**Source.** Concept brief, section 8. No interview line yet.

---

## US-07 · Cancel a single appointment

**Should**

As either party, I want to cancel one appointment, so the time returns to the open pool.

**Acceptance criteria**

- Barber and client can each cancel a booking they are party to.
- The freed time becomes bookable again.
- The other party sees the cancellation on their own page.

**Source.** Concept brief, section 5. Partially supported by interview 02.

---

## US-08 · Recurring unavailability

**Could**

As the barber, I want to mark a recurring commitment such as a class day, so I do not block the same day off every week.

**Source.** Interview 02: school on certain days is predictable. Not MVP.

---

## Stories I could not write

Recorded because the gap is worth more than an invented story.

- **Nothing on how a client chooses between services.** Neither interview touched it. The service list in US-05 is a guess about what a client needs to see.
- **Nothing on repeat booking behaviour.** Whether clients rebook the same slot weekly is unknown, and it would change the data model if they do.
- **Nothing on what a client does when nothing is open.** No evidence on whether they wait, ask, or leave. This is the situation US-08 and a waitlist would serve, and there is no basis for building either yet.
