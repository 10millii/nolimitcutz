# Interview 02

**Date.** Sep 16, 2026
**Subject.** Independent barber. Primary user type, first barber side evidence collected.
**Format.** In person, short question and answer, two questions.

---

## What they said and did

| Said and did | What I concluded |
| --- | --- |
| Said his biggest scheduling problem is having to manually cancel appointments and tell each person. | Cancellation is the workload, not booking. My brief had cancellation as a minor feature on both sides. |
| Said people sometimes still show up after a cancellation, claiming they did not see it. | The failure is delivery and confirmation of receipt, not the cancelling itself. |
| Cancels because of school on certain days. | Some unavailability is predictable and could be set as a recurring block. |
| Said sometimes he does not want to cut because he is tired, and that he is human. | The rest is unpredictable and same day. Any solution has to be fast and require no justification. |

## Features and needs this points at

1. Block off a day or a range in one action, with everything booked inside it cancelled automatically. This is the main ask.
2. Cancellation visible to the client on their own page, so the barber is not the delivery mechanism.
3. Some indicator of whether the client has seen the cancellation, because the barber's stated problem is people not seeing it.
4. Recurring unavailability for fixed commitments such as class days. Not MVP, but the evidence for it is here.

## The surprise

He cancels routinely and for ordinary reasons, including simply being tired. I had treated cancellation as an exception path. For this user it is part of normal weekly operation, which means it deserves first class treatment rather than a delete button.

## Effect on scope

The concept brief cut notifications on the grounds that an in app list proves the same capability. This interview contradicts that: his complaint is specifically that the message does not reach people. Rather than buying SMS or email and a delivery provider, the MVP adds a seen or not seen indicator on cancelled bookings so the barber knows who is still unaware and can contact those people himself. Sending stays out of scope.
