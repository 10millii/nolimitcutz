"""US-02: a client sees their own cancellation without being told."""
from datetime import UTC, date, datetime, time, timedelta
from html import unescape
from unittest import mock

import pytest
from django.db import DatabaseError

from shop import schedule
from shop.models import Booking, Service, WeeklyHours
from tests.test_us04_dates import bare_times

THURSDAY = date(2026, 10, 22)


def eastern(day, hour, minute=0):
    return datetime(2026, 10, day, hour + 4, minute, tzinfo=UTC)


@pytest.fixture
def shop(db, frozen_now):
    WeeklyHours.objects.create(weekday=WeeklyHours.Weekday.THURSDAY, opens_at=time(10), closes_at=time(18))
    return Service.objects.create(name='Fade', duration_minutes=45, price=40)


def book(client, service, start):
    return Booking.objects.create(client=client, service=service, starts_at=start, ends_at=start + timedelta(minutes=45))


def appointments(browser):
    return unescape(browser.get('/appointments/').content.decode())


def test_booking_on_a_closed_day_shows_as_cancelled_with_the_date_it_was_cancelled(as_client, client_user, shop, frozen_now):
    book(client_user, shop, eastern(22, 15))
    schedule.close_day(THURSDAY, now=frozen_now)  # Tuesday, October 20

    html = appointments(as_client)

    assert 'class="plate sm is-cancelled"' in html
    assert 'Cancelled by the barber on Tuesday, October 20, 2026' in html


def test_cancelled_booking_is_not_in_the_upcoming_list(as_client, client_user, shop, frozen_now):
    book(client_user, shop, eastern(22, 15))
    schedule.close_day(THURSDAY, now=frozen_now)

    html = appointments(as_client)
    upcoming = html.split('<h2>Upcoming</h2>')[1].split('<h2>Cancelled</h2>')[0]

    assert 'Nothing coming up.' in upcoming
    assert 'October 22' not in upcoming


def test_no_bookings_at_all_shows_an_empty_state_not_an_error(as_client):
    response = as_client.get('/appointments/')

    assert response.status_code == 200
    assert "You haven't booked anything yet." in unescape(response.content.decode())


def test_closure_is_announced_at_the_top_so_it_cannot_be_missed(as_client, client_user, shop, frozen_now):
    book(client_user, shop, eastern(22, 15))
    schedule.close_day(THURSDAY, now=frozen_now)

    html = appointments(as_client)

    assert html.index('The barber closed Thursday, October 22, 2026.') < html.index('<h2>Upcoming</h2>')
    assert 'Your fade at 3:00pm on Thursday, October 22, 2026 is cancelled.' in html


def test_other_upcoming_bookings_stay_upcoming(as_client, client_user, shop, frozen_now):
    book(client_user, shop, eastern(22, 15))
    book(client_user, shop, eastern(29, 15))
    schedule.close_day(THURSDAY, now=frozen_now)

    upcoming = appointments(as_client).split('<h2>Upcoming</h2>')[1].split('<h2>Cancelled</h2>')[0]

    assert 'October 29, 2026' in upcoming
    assert 'October 22, 2026' not in upcoming


def test_another_clients_cancellation_is_not_shown(as_client, shop, frozen_now):
    from accounts.models import User

    other = User.objects.create_user(username='sam@example.com', password='x', role=User.Role.CLIENT)
    book(other, shop, eastern(22, 15))
    schedule.close_day(THURSDAY, now=frozen_now)

    html = appointments(as_client)

    assert 'The barber closed' not in html
    assert "You haven't booked anything yet." in html


def test_old_cancellations_drop_off_after_a_month(as_client, client_user, shop, frozen_now):
    old = book(client_user, shop, eastern(1, 15))
    Booking.objects.filter(pk=old.pk).update(
        status=Booking.Status.CANCELLED, cancelled_at=eastern(1, 9), cancelled_by=Booking.CancelledBy.BARBER,
    )
    from django.utils import timezone

    with mock.patch.object(timezone, 'now', return_value=datetime(2026, 11, 5, tzinfo=UTC)):
        html = appointments(as_client)

    assert 'October 1, 2026' not in html


def test_cancelled_screen_has_no_bare_times(as_client, client_user, shop, frozen_now):
    book(client_user, shop, eastern(22, 15))
    book(client_user, shop, eastern(29, 11))
    schedule.close_day(THURSDAY, now=frozen_now)

    assert bare_times(appointments(as_client)) == []


def test_error_state_still_says_cancellations_can_not_be_shown(as_client):
    with mock.patch('shop.views.Booking.appointments.filter', side_effect=DatabaseError):
        response = as_client.get('/appointments/')

    assert response.status_code == 503
