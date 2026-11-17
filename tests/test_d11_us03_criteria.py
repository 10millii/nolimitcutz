"""D11: US-03 tests written from the acceptance criteria in docs/backlog.md, not from the code.

One test per criterion. Each test also checks that a neighbouring time IS offered,
so a page that offers nothing at all can't pass by accident.

Clock: frozen at Tuesday Oct 20 2026, 8:00am Eastern (conftest.FROZEN_NOW).
The day under test is Thursday Oct 22 2026.
"""
from datetime import date, datetime, time, timedelta
from urllib.parse import parse_qs, urlparse
from zoneinfo import ZoneInfo

import re

import pytest

from accounts.models import User
from shop.models import Booking, Service, WeeklyHours

SHOP_TZ = ZoneInfo('America/New_York')
THURSDAY = date(2026, 10, 22)


def at(hour, minute=0):
    """Thursday Oct 22 at a shop wall-clock time, as an aware datetime."""
    return datetime.combine(THURSDAY, time(hour, minute), tzinfo=SHOP_TZ)


def offered_starts(html):
    """Every start time the booking page offers, read from the links a client would tap."""
    starts = set()
    for href in re.findall(r'href="([^"]*/book/confirm/[^"]*)"', html):
        query = parse_qs(urlparse(href.replace('&amp;', '&')).query)
        starts.add(datetime.fromisoformat(query['start'][0]))
    return starts


def slot_link(html, when):
    """The confirm link for one offered time, exactly as the page wrote it."""
    for href in re.findall(r'href="([^"]*/book/confirm/[^"]*)"', html):
        href = href.replace('&amp;', '&')
        if datetime.fromisoformat(parse_qs(urlparse(href).query)['start'][0]) == when:
            return href
    raise AssertionError(f'{when} is not offered')


def booking_page(browser, service):
    response = browser.get('/book/', {'service': service.pk, 'date': THURSDAY.isoformat()})
    assert response.status_code == 200
    return response.content.decode()


@pytest.fixture
def thursday_10_to_6(db):
    return WeeklyHours.objects.create(
        weekday=WeeklyHours.Weekday.THURSDAY, opens_at=time(10), closes_at=time(18),
    )


@pytest.fixture
def other_client(db):
    return User.objects.create_user(
        username='kay@example.com', email='kay@example.com', password='another-long-password',
        first_name='Kay', role=User.Role.CLIENT,
    )


def hold(client, service, start):
    return Booking.objects.create(
        client=client, service=service, starts_at=start,
        ends_at=start + timedelta(minutes=service.duration_minutes),
    )


# Criterion 1: Given the barber works until 6pm and a fade takes 45 minutes,
# when a client picks a fade, then 5:30pm is not offered and 5:00pm is.
def test_a_fade_that_would_run_past_closing_is_not_offered(as_client, frozen_now, thursday_10_to_6):
    fade = Service.objects.create(name='Fade', duration_minutes=45, price=35)

    starts = offered_starts(booking_page(as_client, fade))

    assert at(17, 30) not in starts
    assert at(17, 0) in starts


# Criterion 2: Given another client already holds 2:00pm,
# when a client views that day, then 2:00pm is not offered.
def test_a_time_another_client_holds_is_not_offered(as_client, other_client, frozen_now, thursday_10_to_6):
    cut = Service.objects.create(name='Cut', duration_minutes=30, price=25)
    hold(other_client, cut, at(14))

    starts = offered_starts(booking_page(as_client, cut))

    assert at(14) not in starts
    assert at(13, 30) in starts


# Criterion 3 (negative): Given a client picks a time that was taken while they were
# still choosing, when they confirm, then the booking is refused with a message naming
# the conflict, and they are returned to a refreshed list of times.
def test_confirming_a_time_taken_meanwhile_is_refused_and_shows_fresh_times(
    as_client, client_user, other_client, frozen_now, thursday_10_to_6,
):
    cut = Service.objects.create(name='Cut', duration_minutes=30, price=25)

    # Dre opens Thursday, sees 2:00pm, and taps it.
    link = slot_link(booking_page(as_client, cut), at(14))
    confirm_page = as_client.get(link)
    assert confirm_page.status_code == 200

    # While Dre is on the confirm page, Kay books 2:00pm.
    hold(other_client, cut, at(14))

    # Dre presses Book, sending what the confirm form sends.
    query = parse_qs(urlparse(link).query)
    response = as_client.post('/book/confirm/', {
        'service': cut.pk, 'start': query['start'][0], 'minutes': cut.duration_minutes,
    }, follow=True)

    # Refused: Dre holds nothing, Kay still holds 2:00pm.
    assert not Booking.objects.filter(client=client_user).exists()
    assert Booking.objects.get(starts_at=at(14)).client == other_client

    html = response.content.decode()
    # A message naming the conflict: it says which time was lost.
    assert '2:00pm' in html.split('Open times for')[0]
    # A refreshed list: times are offered again, and 2:00pm is no longer among them.
    starts = offered_starts(html)
    assert at(13, 30) in starts
    assert at(14) not in starts
