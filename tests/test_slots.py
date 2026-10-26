"""The pure slot function (US-03, success measure 5). No database, no clock."""
from datetime import UTC, datetime, timedelta

import pytest

from shop.slots import candidate_starts

MIN = timedelta(minutes=1)
STEP = 15 * MIN


def at(hour, minute=0):
    return datetime(2026, 10, 22, hour, minute, tzinfo=UTC)


EARLY = at(0)
TEN_TO_SIX = [(at(10), at(18))]


def test_fade_fits_at_5pm_but_not_5_30_with_a_6pm_close():
    starts = candidate_starts(TEN_TO_SIX, [], 45 * MIN, STEP, EARLY)

    assert at(17) in starts
    assert at(17, 15) in starts  # 5:15 + 45 min ends exactly at 6:00
    assert at(17, 30) not in starts
    assert starts[-1] == at(17, 15)


def test_starts_are_every_15_minutes_from_opening():
    starts = candidate_starts([(at(10), at(11))], [], 30 * MIN, STEP, EARLY)

    assert starts == [at(10), at(10, 15), at(10, 30)]


def test_held_2pm_is_not_offered():
    busy = [(at(14), at(14, 30))]

    starts = candidate_starts(TEN_TO_SIX, busy, 30 * MIN, STEP, EARLY)

    assert at(14) not in starts
    assert at(13, 45) not in starts  # would run into 2:00
    assert at(13, 30) in starts      # ends at 2:00 exactly, back to back is fine
    assert at(14, 30) in starts      # starts as the other ends


def test_service_longer_than_the_day_gets_nothing():
    assert candidate_starts([(at(10), at(10, 30))], [], 45 * MIN, STEP, EARLY) == []


def test_closure_covering_the_day_leaves_nothing():
    closure = [(at(4), at(28 - 24) + timedelta(days=1))]

    assert candidate_starts(TEN_TO_SIX, closure, 30 * MIN, STEP, EARLY) == []


def test_no_windows_means_no_times():
    assert candidate_starts([], [], 30 * MIN, STEP, EARLY) == []


def test_nothing_before_not_before():
    starts = candidate_starts(TEN_TO_SIX, [], 30 * MIN, STEP, not_before=at(15, 5))

    assert starts[0] == at(15, 15)


def test_buffer_pushes_the_next_start_back():
    # US-09 example: 10 minute buffer, 30 minute cut at 2:00, next start 2:40 or later.
    busy = [(at(14), at(14, 30))]

    starts = candidate_starts(TEN_TO_SIX, busy, 30 * MIN, 5 * MIN, EARLY, buffer=10 * MIN)

    assert at(14, 35) not in starts
    assert at(14, 40) in starts
    assert at(13, 20) in starts      # ends 1:50, its own 10 minute gap ends at 2:00
    assert at(13, 25) not in starts  # its gap would run into 2:00


def test_buffer_zero_allows_back_to_back_again():
    busy = [(at(14), at(14, 30))]

    assert at(14, 30) in candidate_starts(TEN_TO_SIX, busy, 30 * MIN, STEP, EARLY, buffer=timedelta(0))


def test_buffer_longer_than_the_window_offers_nothing():
    busy = [(at(10), at(10, 30))]

    assert candidate_starts(TEN_TO_SIX, busy, 30 * MIN, STEP, EARLY, buffer=9 * 60 * MIN) == []


@pytest.mark.parametrize('duration,step', [(timedelta(0), STEP), (30 * MIN, timedelta(0))])
def test_zero_duration_or_step_is_a_programming_error(duration, step):
    with pytest.raises(ValueError):
        candidate_starts(TEN_TO_SIX, [], duration, step, EARLY)
