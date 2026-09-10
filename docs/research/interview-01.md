# Interview 01

**Date.** Sep 10, 2026
**Round.** Workshop 1, Round 1 (practice round, aimed at my own capstone situation)
**Subject.** Classmate, proxy user. Barbershop client, not a barber.
**Length.** About 10 minutes.

---

## What they said and did

| Said and did | What I concluded |
| --- | --- |
| Last visit was about two months ago. He has started cutting his own hair since. | He did not switch barbers, he left the category. That is a bigger signal than anything else in this conversation. |
| Waited about 10 minutes past his appointment time. | The wait was on a booked appointment, so booking was not the failure. |
| The barber was doing something behind the barbershop when he arrived. | The slot was allocated correctly and still did not hold. Nothing in a scheduling database fixes this. |
| Said he values his time, and that if you book a time you should be seen at that time. | Punctuality, not allocation, is what he cared about. My brief assumed the opposite. |

## Interview quality notes

- **Question that earned a story.** "Tell me about the last time you were at the barbershop." It produced the self-cutting detail without prompting.
- **Question that got a shrug.** "What was the wait time like." Leading. It presupposed a wait, so a wait is what I got, and I learned nothing I had not assumed.
- **Where I got a surface answer and failed to get past it.** He said he started cutting his own hair and I moved on to my next question instead of asking what made him start. That was the interview and I let it go.
- **Third question was a hypothetical and a pitch.** "What would you change about barbershop scheduling systems" invited him to design my product. His answer belongs in the right column, not the left.

## Features and needs this points at

1. Slot generation must include a buffer between appointments, not just service duration. Back to back slots with no slack mean one overrun cascades into every appointment behind it, which is exactly the ten minutes he described. Added to Must in the concept brief.
2. Possibly a barber facing view of whether he is running on time. Not built for the MVP. Held as a hypothesis pending interviews 02 and 03.

## The surprise

He stopped going and started cutting his own hair. One person is not a trend, but a user exiting the category entirely is more informative than any feature request, and if it appears again it is a scope conversation rather than a feature.
