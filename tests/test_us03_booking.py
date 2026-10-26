"""US-03: a client sees only start times that fit, and books one."""
from datetime import UTC, datetime, time, timedelta
from html import unescape

import pytest

from accounts.models import User
from shop.models import Booking, Service, WeeklyHours

THURSDAY = '2026-10-22'


def utc(hour, minute=0, day=22):
    return datetime(2026, 10, day, hour, minute, tzinfo=UTC)


def eastern(hour, minute=0):
    return utc(hour + 4, minute)  # EDT, October


@pytest.fixture
def shop(db, frozen_now):
    WeeklyHours.objects.create(weekday=WeeklyHours.Weekday.THURSDAY, opens_at=time(10), closes_at=time(18))
    WeeklyHours.objects.create(weekday=WeeklyHours.Weekday.FRIDAY, opens_at=time(10), closes_at=time(18))
    return {
        'cut': Service.objects.create(name='Cut', duration_minutes=30, price=30),
        'fade': Service.objects.create(name='Fade', duration_minutes=45, price=40),
    }


def times_on(browser, service, day=THURSDAY):
    return unescape(browser.get(f'/book/?service={service.pk}&date={day}').content.decode())


def other_client():
    return User.objects.create_user(username='sam@example.com', password='x', role=User.Role.CLIENT)


def test_fade_offers_5pm_but_not_5_30_with_a_6pm_close(as_client, shop):
    page = times_on(as_client, shop['fade'])

    assert '>5:00pm<' in page
    assert '>5:30pm<' not in page


def test_time_held_by_another_client_is_not_offered(as_client, shop):
    Booking.objects.create(client=other_client(), service=shop['cut'], starts_at=eastern(14), ends_at=eastern(14, 30))

    page = times_on(as_client, shop['cut'])

    assert '>2:00pm<' not in page
    assert '>1:30pm<' in page
    assert '>2:30pm<' in page


def test_every_offered_time_carries_weekday_and_date(as_client, shop):
    page = times_on(as_client, shop['cut'])

    assert 'Thursday, October 22, 2026, until 10:30am' in page


def test_client_books_a_slot(as_client, client_user, shop):
    start = eastern(14).isoformat()

    confirm = unescape(as_client.get('/book/confirm/', {'service': shop['cut'].pk, 'start': start}).content.decode())
    assert 'Book 2:00pm on Thursday, October 22, 2026' in confirm

    response = as_client.post('/book/confirm/', {'service': shop['cut'].pk, 'start': start})

    booking = Booking.appointments.get()
    assert (booking.client, booking.starts_at, booking.ends_at) == (client_user, eastern(14), eastern(14, 30))
    assert response.url == f'/book/{booking.pk}/booked/'
    booked = unescape(as_client.get(response.url).content.decode())
    assert "You're booked for 2:00pm on Thursday, October 22, 2026" in booked


def test_slot_taken_while_choosing_is_refused_by_name_with_a_fresh_list(as_client, shop):
    """US-03 negative: refused, conflict named, returned to a refreshed list of times."""
    start = eastern(14)
    confirm = as_client.get('/book/confirm/', {'service': shop['cut'].pk, 'start': start.isoformat()})
    assert confirm.status_code == 200
    Booking.objects.create(client=other_client(), service=shop['cut'], starts_at=start, ends_at=start + timedelta(minutes=30))

    response = as_client.post('/book/confirm/', {'service': shop['cut'].pk, 'start': start.isoformat()})

    page = unescape(response.content.decode())
    assert response.status_code == 409
    assert "2:00pm on Thursday, October 22, 2026 can't be booked any more." in page
    assert '>2:00pm<' not in page and '>2:30pm<' in page
    assert Booking.appointments.count() == 1


def test_closed_day_shows_closed_and_points_to_the_next_open_day(as_client, shop):
    Booking.objects.create(kind=Booking.Kind.CLOSURE, starts_at=utc(4), ends_at=utc(4, day=23))

    page = times_on(as_client, shop['cut'])

    assert 'The shop is closed on Thursday, October 22, 2026' in page
    assert 'See Friday, October 23' in page


def test_weekday_with_no_hours_says_not_open(as_client, shop):
    page = times_on(as_client, shop['cut'], day='2026-10-26')

    assert "The shop isn't open on Mondays." in page


def test_past_times_today_are_not_offered(as_client, db, monkeypatch):
    from django.utils import timezone

    WeeklyHours.objects.create(weekday=WeeklyHours.Weekday.TUESDAY, opens_at=time(10), closes_at=time(18))
    cut = Service.objects.create(name='Cut', duration_minutes=30, price=30)
    monkeypatch.setattr(timezone, 'now', lambda: utc(17, 5, day=20))  # 1:05pm Eastern

    page = unescape(as_client.get(f'/book/?service={cut.pk}&date=2026-10-20').content.decode())

    assert '>1:00pm<' not in page
    assert '>1:15pm<' in page


def test_tampered_start_is_refused(as_client, shop):
    response = as_client.post('/book/confirm/', {'service': shop['cut'].pk, 'start': eastern(14, 7).isoformat()})

    assert response.status_code == 409
    assert not Booking.objects.exists()


def test_garbage_params_go_back_to_booking(as_client, shop):
    assert as_client.get('/book/confirm/', {'service': 'x', 'start': 'nope'}).url == '/book/'
    assert as_client.get('/book/?service=999&date=not-a-date').status_code == 200


def test_booked_page_is_only_for_its_own_client(as_client, shop):
    booking = Booking.objects.create(client=other_client(), service=shop['cut'], starts_at=eastern(14), ends_at=eastern(14, 30))

    assert as_client.get(f'/book/{booking.pk}/booked/').status_code == 404


def test_htmx_request_returns_the_page_and_htmx_selects_the_picker(as_client, shop):
    response = as_client.get(f'/book/?service={shop["fade"].pk}&date={THURSDAY}', HTTP_HX_REQUEST='true')

    assert response.status_code == 200
    assert 'id="picker"' in response.content.decode()
