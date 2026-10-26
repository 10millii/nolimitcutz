"""Slot generation. A pure function: no database, no clock, no timezone lookups.

Everything here is in UTC. Turning a shop-local day into UTC instants happens in
schedule.py (the day window adapter), so this module never sees a 23 or 25 hour day.
"""
from datetime import datetime, timedelta

Interval = tuple[datetime, datetime]


def candidate_starts(
    windows: list[Interval],
    busy: list[Interval],
    duration: timedelta,
    step: timedelta,
    not_before: datetime,
    buffer: timedelta = timedelta(0),
) -> list[datetime]:
    """Start times, in order, for a service of `duration` that fit the day.

    windows     working windows, UTC, half-open [start, end)
    busy        active appointments and closures that day, UTC, half-open
    duration    length of the service
    step        spacing of candidate starts, counted from each window's opening
    not_before  earliest allowed start; passed in so this function never calls now()
    buffer      gap required after every appointment, existing or new (ADR 0005).
                Fixed at 0 until US-09.

    A start s is offered when:
      - s >= not_before
      - [s, s + duration) sits fully inside one window (fit-to-close, PRD §8.1)
      - [s, s + duration + buffer) overlaps no busy interval extended by buffer at its end
    """
    if duration <= timedelta(0) or step <= timedelta(0):
        raise ValueError('duration and step must be positive')

    blocked = [(start, end + buffer) for start, end in busy]
    starts = []
    for window_start, window_end in sorted(windows):
        s = window_start
        while s + duration <= window_end:
            claim_end = s + duration + buffer
            if s >= not_before and not any(s < b_end and b_start < claim_end for b_start, b_end in blocked):
                starts.append(s)
            s += step
    return starts
