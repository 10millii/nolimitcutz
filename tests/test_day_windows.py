"""The day window adapter: shop-local hours to UTC, across the Nov 1 2026 DST change."""
from datetime import UTC, date, datetime, time
from zoneinfo import ZoneInfo

from shop.models import WeeklyHours
from shop.schedule import day_windows, local_day_span, one_month_after

EASTERN = ZoneInfo('America/New_York')
TEN_TO_SIX = WeeklyHours(weekday=0, opens_at=time(10), closes_at=time(18))


def test_before_dst_ends_10am_eastern_is_14_utc():
    assert day_windows(date(2026, 10, 31), TEN_TO_SIX, EASTERN) == [
        (datetime(2026, 10, 31, 14, tzinfo=UTC), datetime(2026, 10, 31, 22, tzinfo=UTC)),
    ]


def test_on_nov_1_dst_has_ended_and_10am_eastern_is_15_utc():
    assert day_windows(date(2026, 11, 1), TEN_TO_SIX, EASTERN) == [
        (datetime(2026, 11, 1, 15, tzinfo=UTC), datetime(2026, 11, 1, 23, tzinfo=UTC)),
    ]


def test_nov_1_is_a_25_hour_day():
    start, end = local_day_span(date(2026, 11, 1), EASTERN)

    assert (end - start).total_seconds() == 25 * 3600


def test_no_hours_means_no_window():
    assert day_windows(date(2026, 10, 31), None, EASTERN) == []


def test_one_month_after():
    assert one_month_after(date(2026, 10, 22)) == date(2026, 11, 22)
    assert one_month_after(date(2026, 1, 31)) == date(2026, 2, 28)
    assert one_month_after(date(2026, 12, 15)) == date(2027, 1, 15)
