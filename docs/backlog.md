# Backlog

Lab 3, Sep 17 2026. Ten stories, MoSCoW banded, MVP slice named at the bottom.

Every story points at evidence. Where the evidence is my own assumption rather than a person, it says so, because an unlabelled assumption is the thing this exercise is built to catch.

## Evidence sources

- `docs/research/interview-01.md` - client, Sep 10. Waited ten minutes on a booked appointment, stopped going, cuts his own hair now.
- `docs/research/interview-02.md` - barber, Sep 16, in person. Cancels routinely for class and fatigue, messages each client by hand, some never see it. Two clients once arrived for the same slot because one had booked the following week and misread the date. He pays for SimplyBook.

---

## US-01 - Block off a day and cancel everything inside it

**Band.** Must. **In MVP slice.**

As the barber, I want to close off a day or a block of time in one action, so I can cancel when class or tiredness gets in the way without messaging people one by one.

**Acceptance criteria**

- Given the barber has three bookings on Thursday, when he marks Thursday unavailable, then all three are cancelled and Thursday shows no bookable times.
- Given a day has been marked unavailable, when a client opens the booking page, then no start times are offered on that day.
- Negative: given the barber marks a day unavailable that has no bookings on it, when the action completes, then it succeeds and reports that nothing was cancelled, rather than failing or reporting an error.

**Evidence.** Interview 02, Sep 16. He named manual cancelling as his biggest scheduling problem, driven by class days and by being tired.

---

## US-02 - Client sees their own cancellation without being told

**Band.** Must. **In MVP slice.**

As a client, I want to see that my appointment has been cancelled, so I do not turn up to a closed shop.

**Acceptance criteria**

- Given a client had a booking on a day the barber then closed, when the client opens their appointments page, then that booking is shown as cancelled with the date it was cancelled.
- Given a booking has been cancelled, when the client views their upcoming appointments, then it does not appear as active in that list.
- Negative: given a client has no bookings at all, when they open their appointments page, then they see an empty state and not an error or a blank screen.

**Evidence.** Interview 02, Sep 16. People still show up after he cancels and tell him they did not see the message.

---

## US-03 - See and book a time that actually fits

**Band.** Must. **In MVP slice.**

As a client, I want to be offered only start times that can genuinely fit the service I picked, so I am not given a time the barber cannot honour.

**Acceptance criteria**

- Given the barber works until 6pm and a fade takes 45 minutes, when a client picks a fade, then 5:30pm is not offered and 5:00pm is.
- Given another client already holds 2:00pm, when a client views that day, then 2:00pm is not offered.
- Negative: given a client picks a time that was taken while they were still choosing, when they confirm, then the booking is refused with a message naming the conflict, and they are returned to a refreshed list of times.

**Evidence.** Interview 01, Sep 10, plus the concept brief's core loop. The client's appointment existed and still did not hold, which is the same failure from the other side.

---

## US-04 - Unmistakable date on booking and confirmation

**Band.** Must. **In MVP slice.**

As a client, I want the weekday and date of my appointment stated unmistakably when I book and whenever I look it up, so I do not arrive a week early.

**Acceptance criteria**

- Given a client is choosing a slot, when times are listed, then each one shows the weekday and the calendar date, never a bare clock time.
- Given a client has just confirmed, when the confirmation is shown, then it states the weekday, the full date, and how many days away the appointment is.
- Negative: given a client holds bookings at the same weekday and time in two different weeks, when they view their appointments, then the two are distinguished by date and neither is displayed as time only.

**Evidence.** Interview 02, Sep 16. Two clients arrived for the same slot. One had booked the same time the following week through the barber's existing booking site, misread the date, and came seven days early.

---

## US-05 - Publish working hours and a service list

**Band.** Must. **In MVP slice.**

As the barber, I want to set my weekly hours and my services once, so clients can book without asking me what is open.

**Acceptance criteria**

- Given the barber sets Tuesday hours of 10am to 6pm, when a client views Tuesday, then times are offered only inside that window.
- Given the barber adds a service with a name, a duration and a price, when a client books, then that service is selectable and its duration governs which times fit.
- Negative: given the barber has set no hours at all, when a client opens the booking page, then they see a message saying no times are published, not an empty grid or an error.

**Evidence.** Implied by interview 02 rather than stated. For him to cancel bookings there must be published hours and existing bookings. Labelled as inference, not a quote.

---

## US-06 - Barber sees who has seen a cancellation

**Band.** Should.

As the barber, I want to see which affected clients have opened the app since I cancelled, so I only chase the ones who still do not know.

**Acceptance criteria**

- Given the barber cancelled a day affecting four clients, when he views that cancellation, then each client is listed as seen or not seen.
- Given a client opens their appointments page after a cancellation, when the barber refreshes, then that client moves from not seen to seen.
- Negative: given no affected client has opened the app yet, when the barber views the cancellation, then all four show as not seen rather than the list appearing empty.

**Evidence.** Interview 02, Sep 16. His complaint is specifically that people do not see the message, so knowing who is still unaware is the part he cannot get today.

---

## US-07 - Cancel a single appointment

**Band.** Should.

As either party, I want to cancel one appointment, so the time goes back into the open pool.

**Acceptance criteria**

- Given a client cancels their 3pm booking, when the barber views that day, then 3pm is bookable again and the cancellation is visible to him.
- Given the barber cancels one booking, when that client opens their appointments page, then it shows as cancelled.
- Negative: given a client tries to cancel a booking that is not theirs, when they attempt it, then the action is refused and nothing changes.

**Evidence.** Implied by interview 02, which is about cancelling at scale. Single cancellation is the smaller case and is labelled as inference.

---

## US-08 - Upcoming appointments list for each role

**Band.** Should.

As either party, I want a list of my upcoming appointments, so I know what is coming without asking anyone.

**Acceptance criteria**

- Given a client holds two future bookings, when they open their appointments page, then both appear in date order with weekday and date.
- Given the barber has bookings today and next week, when he opens his schedule, then today's are shown first.
- Negative: given every booking a client held has been cancelled, when they open the page, then they see an empty upcoming list and their cancellations in a separate section.

**Evidence.** Inference from both interviews. Neither person asked for a list. It is the cheapest substitute for the notifications I am not building, so it is labelled as my own design decision.

---

## US-09 - Buffer between appointments

**Band.** Should.

As the barber, I want a gap after each appointment, so one cut running long does not push everyone behind it late.

**Acceptance criteria**

- Given a buffer of 10 minutes and a 30 minute cut booked at 2:00pm, when a client views that day, then the next offered start is 2:40pm or later.
- Given the buffer is changed to 0, when times are regenerated, then adjacent bookings become possible again.
- Negative: given a buffer longer than the whole working window, when times are generated, then none are offered and the barber is told the buffer is too large, rather than the page failing.

**Evidence.** Interview 01, Sep 10. He waited ten minutes on a booked appointment because the barber was behind the shop, and stopped going to him entirely.

---

## US-10 - Recurring unavailability

**Band.** Could.

As the barber, I want to mark a recurring commitment such as a class day, so I do not block off the same day every week by hand.

**Acceptance criteria**

- Given the barber marks Wednesdays unavailable until December, when a client views any Wednesday in that range, then no times are offered.
- Negative: given a recurring block is removed, when a client views a future Wednesday, then times are offered again and past cancellations are not reinstated.

**Evidence.** Interview 02, Sep 16. Class on certain days is predictable, unlike the tiredness cancellations. Deliberately Could, because blocking a day by hand already solves it.

---

## Won't - this semester

Each one names why. Not now is a decision, not a deletion.

- **Payments.** A provider, webhook handling, and a refund path on cancellation. Large failure surface, and he settles in the chair already.
- **Sending SMS or email.** The one I was wrong about first. I cut it thinking an in-app list was equivalent, but interview 02 showed his real problem is messages not reaching people, so a page they never open is worse than a text. Building delivery is still too much for one semester, so US-06 shows him who has not seen a cancellation and he sends it himself. If the seen indicator shows clients never check the app, email moves to Must.
- **Preventing simultaneous double booking as a user feature.** No user reported it. The two clients who clashed did so because one misread a date, which is US-04. The database still gets an exclusion constraint as an integrity rule, recorded in `docs/decisions/0002`, but it is an architecture decision and not a story.
- **Multiple barbers and shop discovery.** Same slot logic with a shop entity, a search page, and a barber selection step on top. One barber is the honest scope.
- **Waitlists.** No evidence. I do not know what a client does when nothing is open, and I would be guessing at the whole flow.
- **Reviews, loyalty points, photo galleries.** None of them is needed for a haircut to happen.

---

## MVP slice

**US-05, US-03, US-04, US-01, US-02.** Five stories, smaller than the Must column, which also holds US-06 in Should and everything above.

The demo it supports, start to finish, with nothing imagined:

1. The barber signs in and publishes Tuesday to Saturday hours and one service, a 30 minute cut. (US-05)
2. A client signs in and is offered real times on a real day. (US-03)
3. The client books Thursday at 2pm and the confirmation says Thursday, the date, and that it is two days away. (US-04)
4. Something comes up. The barber marks Thursday unavailable in one action. (US-01)
5. The client opens the app and sees the appointment is cancelled, without the barber having texted them. (US-02)

That is the job in the §4 statement done end to end: plans changed, and the person counting on him found out.

US-04 is in the slice rather than held back because it is the cheapest story here and it carries the strongest evidence in the backlog, a real client who turned up a week early on a real booking site.

US-06, the seen indicator, is deliberately outside the slice. It makes the product better for the barber but the demo above already proves the loop without it.

## Stories I could not write

The gaps are worth more than invented stories.

- **Nothing on how a client chooses between services.** Neither interview touched it. The service list in US-05 is my guess at what a client needs to see.
- **Nothing on whether he would leave SimplyBook.** He pays for a tool that already holds his bookings. If he would not switch, my product has a much narrower reason to exist. This is the first question for interview 03 and I have no evidence either way.
- **Nothing on repeat booking behaviour.** If clients rebook the same weekday weekly, that changes the data model, and US-04 suggests they might.
- **Nothing on what a client does when nothing is open.** No basis for a waitlist or for US-10 beyond Could.
