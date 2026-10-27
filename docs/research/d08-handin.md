# D08 · Hand-in pack

Raw material for the Discovery Log. Not part of the log itself.

## Commits

| Commit | What | Link |
|---|---|---|
| `0096596` | Services CRUD checks, break attempts, two confirm-page fixes, ADRs 0007–0008, the full D08 note including section 5 | https://github.com/10millii/nolimitcutz/commit/0096596 |

**Commit message:** mine, dictated. It replaced the agent's original message on the first version of this commit (`193bee6`) before pushing.

## Key moments from the session

The agent's replies are condensed. My messages are quoted as I sent them.

### 1 · Asked where to start

> **Me:** so where do i start one right now

The agent pointed me at section 1 of `d08-crud.md` and said to write the four lines before anything else, "what you want to happen, not what the code does now".

### 2 · My four lines, checked against the code before any test

I wrote the four lines. The agent compared them with the code and found:

- **Create:** my 15-minute rule didn't exist. The code accepted 20 or 50 minutes.
- **Read:** I said the barber sees inactive services. The code hid them.
- **Update:** "bookings keep their original price" couldn't be tested at all, because bookings don't store a price.
- **Delete:** "until manually rescheduled" named a feature the app doesn't have.

My decisions:

> **Me:** Option (b) — Cut "and price" from the line for now, since no screen currently shows the historical booking price and adding a schema migration is out of scope for this task.

> **Me:** Rephrase the line to "until the barber or client cancels it" so it reflects current functionality without implying a new rescheduling feature.

### 3 · Checks before the code changed: 4 failed, 9 passed

The checks failed exactly where the comparison above predicted. Two of the agent's own first checks were wrong:

- One expected "Cut" where the page writes "cut".
- One loaded the booking page with no hours set.

The agent caught and fixed both itself. Its words: *"Both are setup mistakes in my tests."*

### 4 · Break attempts

I picked 12 attempts from the agent's list of candidates. Three real failures turned up, all in Update and Delete, and all needing two people or two tabs acting at once:

- **Two tabs:** an edit in one tab was silently lost when the other tab saved.
- **Length changed while the client was confirming:** a client agreed to 30 minutes and was booked for 45.
- **Service removed while the client was confirming:** the client was sent back to the booking page with no explanation.

I chose which to fix:

> **Me:** Skip Fix #1 (Version locking): Leave as a documented concurrency finding in Section 3 and Section 5.

### 5 · Agent pushback on my writing

- **Section 4, item 2:** the agent pointed out that login doesn't stop the two-tab problem, because both tabs belong to the same barber.
- **ADR numbers:** mine were numbered 001 and 002, but 0001 and 0002 already existed, so the agent renumbered them 0007 and 0008.
- **Section 5:** the agent said my draft named two verbs and cited no table row. Its words: *"Your own table points to **Update** as the single hardest."*

## Did I correct the agent?

**No.** In this session I never had to correct the agent. The corrections went the other way:

- The agent caught gaps in my spec (the price half of Update, the reschedule wording).
- It caught its own test mistakes.
- It questioned my section 4 and section 5 reasoning.

That is the honest answer, and it's a finding in itself: building against written checks left the agent little room to go wrong unnoticed.

## Still to do

- [x] Section 5 written and committed
- [x] Commit message in my own words, pushed
- [ ] Get the conversation link
- [ ] Copy all of this into the Discovery Log template
