# Visual direction

Static prototype for the backlog. Written before the build, Oct 2026.

## The idea

The product's whole case is that a date can't be misread and a cancellation can't be missed. So the date is the loudest thing on every screen that shows a booking. It's set big and wide, like lettering on a shop window. When a booking is cancelled, the weekday is struck through in red. The client opens the app and sees **~~Thursday~~** before reading a word.

That's the one bold move. Everything else stays quiet: one column, plain lists, few borders.

## Colour

Taken from the shop rather than from a template: a porcelain sink, a bottle-green leather chair, the brass on the chair's footrest.

| Token | Hex | Use |
|---|---|---|
| Porcelain | `#EDF1EE` | Page background. Cool, not cream. |
| Paper | `#FAFBFA` | Inputs, selectable rows |
| Bottle | `#183D33` | Text, primary buttons, rules. It's a real green, not a stand-in for black. |
| Muted | `#4E655D` | Secondary text (5.6:1 on porcelain) |
| Brass | `#A9802F` | Focus rings, the "in 2 days" underline. Never text. |
| Alarm | `#A4241B` | Cancelled, refused, destructive actions. Only used when something is cancelled or wrong. |

## Type

One Google Font, **Archivo**, used across its width axis instead of pairing two families.

- **Wide (125%), 800 to 850 weight:** the wordmark, page headings, and the weekday on the date plate.
- **Normal width, 400 to 700:** everything else.
- **Times:** 112% width, 750 weight, tabular figures so columns of times line up.

Scale (from Bringhurst's classical scale, in px): 14, 16, 21, 24, 36, 48 to 60.

## Layout

Phone first, 375px. Left-aligned, single column, at most 34rem wide. On desktop, barber screens widen to two columns.

```
Client, phone                Barber, desktop
┌───────────────────┐        ┌──────────────────────────────────────┐
│ NOLIMITCUTZ   nav │        │ NOLIMITCUTZ      Schedule Close Hours│
├━━━━━━━━━━━━━━━━━━━┤        ├━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┤
│ ━━━━━━━━━━━━━━━━━ │        │ Today, Tue…        │ Coming up       │
│ Thursday          │        │ 11:00am  Marcus J. │ Thursday, Oct 8 │
│ October 8, 2026   │        │ 1:00pm   Dre W.    │  11:00am …      │
│ 3:00pm to 3:45pm  │        │ 4:30pm   Kofi A.   │ Close this day  │
│ in 2 days         │        │                    │                 │
│ ───────────────── │        └──────────────────────────────────────┘
│ [ Book Thursday ] │
└───────────────────┘
```

## Rules

- **No bare times.** Every booking time carries its weekday and full date ("Thursday, October 8, 2026"), including in lists (PRD §8.6, success measure 3).
- **Actions keep their name.** "Book" leads to "Booked". "Close Thursday" leads to "Thursday is closed". "Cancel appointment" leads to "Appointment cancelled".
- **Be honest about delivery.** Wherever the barber cancels, the screen says the app doesn't text or email anyone.
- **Errors say what happened and what to do next.** No apologies.
- **Avoided on purpose:** all-caps labels, eyebrow text, middle-dot separators, arrows on buttons, identical shadowed cards, and decorative motion.

## Checked against the defaults

My first instinct was a black page with a barber-pole red accent. That's the "dark plus one loud colour" look any barbershop site would get, so I dropped it for the porcelain and bottle palette. I also considered a stencil display face. It looked like a theme, and wide Archivo reads better at small sizes on a phone.
