"""US-05: the barber publishes weekly hours."""
from datetime import time

import pytest
from django.db import IntegrityError

from shop.models import WeeklyHours

TUESDAY = WeeklyHours.Weekday.TUESDAY


def hours_post(**days):
    """Form data for the hours page. days maps weekday number to (opens, closes)."""
    data = {}
    for day, (opens, closes) in days.items():
        data[f'open_{day}'] = 'on'
        data[f'opens_{day}'] = opens
        data[f'closes_{day}'] = closes
    return data


def test_barber_sets_tuesday_10_to_6(as_barber):
    response = as_barber.post('/barber/hours/', hours_post(**{str(TUESDAY): ('10:00', '18:00')}), follow=True)

    assert WeeklyHours.objects.get(weekday=TUESDAY).opens_at == time(10)
    assert WeeklyHours.objects.get(weekday=TUESDAY).closes_at == time(18)
    assert WeeklyHours.objects.count() == 1
    assert 'Hours saved' in response.content.decode()


def test_unticking_a_day_closes_it(as_barber):
    WeeklyHours.objects.create(weekday=TUESDAY, opens_at=time(10), closes_at=time(18))

    as_barber.post('/barber/hours/', {})

    assert not WeeklyHours.objects.exists()


def test_closing_before_opening_is_refused_and_nothing_changes(as_barber):
    WeeklyHours.objects.create(weekday=TUESDAY, opens_at=time(10), closes_at=time(18))

    response = as_barber.post('/barber/hours/', hours_post(**{
        str(TUESDAY): ('09:00', '17:00'),
        str(WeeklyHours.Weekday.WEDNESDAY): ('18:00', '10:00'),
    }))

    page = response.content.decode()
    assert "Your hours weren't saved." in page
    assert 'Wednesday closes before it opens' in page
    # The valid Tuesday change was not half-applied either.
    assert WeeklyHours.objects.get(weekday=TUESDAY).opens_at == time(10)
    assert WeeklyHours.objects.count() == 1


def test_ticked_day_without_times_is_refused(as_barber):
    response = as_barber.post('/barber/hours/', {f'open_{TUESDAY}': 'on'})

    assert 'Set both an opening and a closing time for Tuesday' in response.content.decode()
    assert not WeeklyHours.objects.exists()


def test_empty_state_when_no_hours(as_barber):
    page = as_barber.get('/barber/hours/').content.decode()

    assert "You haven't published any hours." in page


def test_database_refuses_closing_before_opening(db):
    with pytest.raises(IntegrityError):
        WeeklyHours.objects.create(weekday=TUESDAY, opens_at=time(18), closes_at=time(10))
