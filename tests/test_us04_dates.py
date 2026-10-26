"""US-04: weekday and date unmistakable everywhere a booking time appears.

Includes success measure 3: a scan of every rendered booking screen that fails on any
clock time whose surrounding block doesn't also carry a weekday and a full date.
"""
import re
from datetime import UTC, datetime, time, timedelta
from html import unescape
from html.parser import HTMLParser
from unittest import mock

import pytest
from django.db import DatabaseError

from accounts.models import User
from shop.models import Booking, Service, WeeklyHours
from shop.templatetags.shop_tags import days_away

CLOCK = re.compile(r'\b\d{1,2}:\d{2}(?:am|pm)\b')
WEEKDAY = re.compile(r'\b(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\b')
FULL_DATE = re.compile(r'\b(?:January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2}, \d{4}\b')
# The smallest element that has to carry the date along with any time inside it.
BLOCKS = {'li', 'div', 'p', 'a', 'button', 'h1', 'h2', 'h3', 'td', 'section', 'main'}


class BareTimeFinder(HTMLParser):
    """Collects every clock time whose innermost block lacks a weekday or a full date."""

    def __init__(self):
        super().__init__()
        self.stack = []  # (tag, text parts, times found directly in this block)
        self.bare = []

    def handle_starttag(self, tag, attrs):
        if tag in BLOCKS:
            self.stack.append((tag, [], []))

    def handle_endtag(self, tag):
        if tag not in BLOCKS or not self.stack:
            return
        _, parts, times = self.stack.pop()
        text = ' '.join(parts)
        if times and not (WEEKDAY.search(text) and FULL_DATE.search(text)):
            self.bare.extend((t, text.strip()) for t in times)
        if self.stack:
            self.stack[-1][1].append(text)

    def handle_data(self, data):
        if not self.stack:
            return
        self.stack[-1][1].append(data)
        self.stack[-1][2].extend(CLOCK.findall(data))


def bare_times(html):
    finder = BareTimeFinder()
    finder.feed(html)
    return finder.bare


def eastern(day, hour, minute=0):
    return datetime(2026, 10, day, hour + 4, minute, tzinfo=UTC)  # EDT


@pytest.fixture
def shop(db, frozen_now):
    WeeklyHours.objects.create(weekday=WeeklyHours.Weekday.THURSDAY, opens_at=time(10), closes_at=time(18))
    return Service.objects.create(name='Cut', duration_minutes=30, price=30)


def book(client, service, start):
    return Booking.objects.create(client=client, service=service, starts_at=start, ends_at=start + timedelta(minutes=30))


def page(browser, url, **params):
    return unescape(browser.get(url, params).content.decode())


# Acceptance criteria


def test_times_listed_for_booking_show_weekday_and_date(as_client, shop):
    html = page(as_client, '/book/', service=shop.pk, date='2026-10-22')

    assert 'Thursday, October 22, 2026, until 10:30am' in html
    assert bare_times(html) == []


def test_confirmation_states_weekday_full_date_and_days_away(as_client, client_user, shop):
    start = eastern(22, 14)
    response = as_client.post('/book/confirm/', {'service': shop.pk, 'start': start.isoformat()})

    html = page(as_client, response.url)

    assert '<span class="wd">Thursday</span>' in html
    assert '<span class="date">October 22, 2026</span>' in html
    assert '<span class="away">in 2 days</span>' in html  # frozen now: Tuesday, October 20


def test_same_weekday_and_time_in_two_weeks_are_told_apart_by_date(as_client, client_user, shop):
    """US-04 negative: two Thursdays at 2:00pm are never shown as just '2:00pm'."""
    book(client_user, shop, eastern(22, 14))
    book(client_user, shop, eastern(29, 14))

    html = page(as_client, '/appointments/')

    assert 'October 22, 2026' in html and 'October 29, 2026' in html
    assert 'in 2 days' in html and 'in 9 days' in html
    assert bare_times(html) == []


# Success measure 3: every booking screen, scanned


def test_no_booking_screen_shows_a_bare_time(as_client, client_user, shop):
    taken_by_other = User.objects.create_user(username='sam@example.com', password='x', role=User.Role.CLIENT)
    mine = book(client_user, shop, eastern(22, 11))
    book(client_user, shop, eastern(29, 11))
    start = eastern(22, 14)

    screens = {
        'book': page(as_client, '/book/', service=shop.pk, date='2026-10-22'),
        'confirm': page(as_client, '/book/confirm/', service=shop.pk, start=start.isoformat()),
        'booked': page(as_client, f'/book/{mine.pk}/booked/'),
        'appointments': page(as_client, '/appointments/'),
    }
    book(taken_by_other, shop, start)
    screens['conflict'] = unescape(
        as_client.post('/book/confirm/', {'service': shop.pk, 'start': start.isoformat()}).content.decode()
    )

    for name, html in screens.items():
        assert CLOCK.search(html), f'{name} rendered no times, so the scan proved nothing'
        assert bare_times(html) == [], f'{name} shows a time without weekday and date'


def test_the_scan_catches_a_bare_time():
    """Guard the guard: if the scan can't fail, success measure 3 is unchecked."""
    assert bare_times('<ul><li>2:00pm</li></ul>') == [('2:00pm', '2:00pm')]
    assert bare_times('<ul><li>Thursday 2:00pm</li></ul>') != []
    assert bare_times('<ul><li>2:00pm on Thursday, October 22, 2026</li></ul>') == []


# Days away, counted in shop-local calendar days


@pytest.mark.parametrize('start,expected', [
    (datetime(2026, 10, 20, 23, tzinfo=UTC), 'today'),       # 7pm Eastern, same day
    (datetime(2026, 10, 21, 3, 30, tzinfo=UTC), 'today'),    # 11:30pm Eastern Oct 20, already Oct 21 in UTC
    (datetime(2026, 10, 21, 14, tzinfo=UTC), 'tomorrow'),
    (datetime(2026, 10, 22, 18, tzinfo=UTC), 'in 2 days'),
    (datetime(2026, 11, 2, 15, tzinfo=UTC), 'in 13 days'),   # across the DST change
])
def test_days_away_counts_shop_calendar_days(frozen_now, start, expected):
    assert days_away(start) == expected


# Appointments page states


def test_appointments_empty_state(as_client):
    html = page(as_client, '/appointments/')

    assert "You haven't booked anything yet." in html


def test_appointments_error_state_says_cancellations_can_not_be_shown(as_client):
    with mock.patch('shop.views.Booking.appointments.filter', side_effect=DatabaseError):
        response = as_client.get('/appointments/')

    assert response.status_code == 503
    assert "this page can't show whether anything was cancelled" in unescape(response.content.decode())


def test_appointments_lists_only_my_upcoming_active_bookings(as_client, client_user, shop):
    other = User.objects.create_user(username='sam@example.com', password='x', role=User.Role.CLIENT)
    book(other, shop, eastern(22, 15))
    book(client_user, shop, eastern(19, 14))  # yesterday
    book(client_user, shop, eastern(22, 14))

    html = page(as_client, '/appointments/')

    assert 'October 22, 2026' in html
    assert '3:00pm' not in html
    assert 'October 19, 2026' not in html


def test_barber_cannot_open_client_appointments(as_barber):
    assert as_barber.get('/appointments/').status_code == 403
