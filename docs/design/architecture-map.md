# Architecture map · MVP slice

Every box names the requirement it serves. The arrows follow the US-03 booking trace in `docs/03-architecture.md` §5 (numbers match its steps).

```
 ┌────────────────────────────────────────┐
 │ BROWSER  (phone first, 375px)          │  NFR phone first
 │  HTML forms + htmx.min.js              │  US-03 (times swap)
 └───┬──────────────▲─────────────────────┘
  1,3,8 HTTP      6,11,12 HTML / fragment
     │              │
 ┌───▼──────────────┴─────────────────────────────────────────────┐
 │ DJANGO  (one process, gunicorn, WhiteNoise for static)          │  NFR deployment
 │                                                                 │
 │  ┌───────────────────────┐   ┌───────────────────────────────┐  │
 │  │ Auth + roles          │   │ booking_date template filter  │  │
 │  │ session, barber|client│   │ weekday + full date + in N d  │  │
 │  │ PRD §3, §8.8          │   │ US-04, PRD §8.6, SM3          │  │
 │  └───────────────────────┘   └───────────────────────────────┘  │
 │                                                                 │
 │  ┌───────────────────────┐   ┌───────────────────────────────┐  │
 │  │ Client views          │   │ Barber views                  │  │
 │  │ book, times (HTMX),   │   │ hours, services, close day    │  │
 │  │ confirm, appointments │   │ US-05, US-01                  │  │
 │  │ US-03, US-04, US-02   │   └──────────────┬────────────────┘  │
 │  └──┬────────────────┬───┘                  │                   │
 │     │ 5              │                      │                   │
 │  ┌──▼─────────────┐  │        ┌─────────────▼─────────────────┐ │
 │  │ Day window     │  │        │ Close-day service             │ │
 │  │ adapter        │  │        │ one transaction: cancel day,  │ │
 │  │ local → UTC    │  │        │ insert closure row            │ │
 │  │ PRD §8.7, DST  │  │        │ US-01, PRD §8.3, ADR 0004     │ │
 │  └──┬─────────────┘  │        └─────────────┬─────────────────┘ │
 │  ┌──▼─────────────┐  │                      │                   │
 │  │ Slot generator │  │                      │                   │
 │  │ PURE, no DB    │  │                      │                   │
 │  │ US-03, SM5     │  │                      │                   │
 │  └────────────────┘  │                      │                   │
 └──────────────────────┼──────────────────────┼───────────────────┘
                 2,4,10 │ SQL                  │ SQL
 ┌──────────────────────▼──────────────────────▼───────────────────┐
 │ POSTGRESQL  (Heroku Postgres, ADR 0006)                         │  NFR integrity
 │  User · WeeklyHours · Service · Booking (appointment|closure)   │
 │  Booking: EXCLUDE gist tstzrange(starts_at, ends_at) WITH &&    │  ADR 0002, SM4
 │           WHERE status = 'active'                               │
 │  closures share the constraint → no booking on a closed day     │  ADR 0004
 └─────────────────────────────────────────────────────────────────┘

 ┌─────────────────────────────────────────────────────────────────┐
 │ pytest (runs against real Postgres)                             │  NFR testing
 │  slot unit · DST adapter · two-thread double booking ·          │  SM3, SM4, SM5
 │  close-day race · bare-times scan                               │
 └─────────────────────────────────────────────────────────────────┘
```

**Not drawn, on purpose:** email/SMS, payments, SimplyBook sync, REST API, JS framework, worker, cache, second barber. None is needed by a slice story (PRD §6 non-goals).

SM = success measure in PRD §5.
