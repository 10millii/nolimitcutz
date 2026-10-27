"""D08: the four verb lines for Services, one group of checks each (docs/research/d08-crud.md §1)."""
from datetime import UTC, datetime
from html import unescape

import pytest

from shop.models import Booking, Service, WeeklyHours

pytestmark = pytest.mark.django_db


def text(response):
    return unescape(response.content.decode())


@pytest.fixture
def cut(db):
    return Service.objects.create(name='Cut', duration_minutes=30, price='30.00')


# Create: title, price, duration; price not negative; duration in 15-minute increments.

def test_create_adds_a_service_with_title_price_and_duration(as_barber):
    response = as_barber.post('/barber/services/add/', {'name': 'Fade', 'duration_minutes': 45, 'price': '35'}, follow=True)
    assert 'Fade added.' in text(response)
    fade = Service.objects.get(name='Fade')
    assert (fade.duration_minutes, str(fade.price), fade.is_active) == (45, '35.00', True)


def test_create_rejects_a_negative_price(as_barber):
    response = as_barber.post('/barber/services/add/', {'name': 'Fade', 'duration_minutes': 45, 'price': '-5'})
    assert 'The price can\'t be negative.' in text(response)
    assert not Service.objects.exists()


@pytest.mark.parametrize('minutes', [5, 20, 50, 485])
def test_create_rejects_a_duration_off_the_15_minute_step(as_barber, minutes):
    response = as_barber.post('/barber/services/add/', {'name': 'Fade', 'duration_minutes': minutes, 'price': '35'})
    assert response.status_code == 200
    assert not Service.objects.exists()


@pytest.mark.parametrize('minutes', [15, 60, 480])
def test_create_accepts_durations_on_the_15_minute_step(as_barber, minutes):
    as_barber.post('/barber/services/add/', {'name': 'Fade', 'duration_minutes': minutes, 'price': '35'})
    assert Service.objects.get(name='Fade').duration_minutes == minutes


# Read: the barber sees active and inactive services; a client sees only bookable ones.

def test_read_barber_sees_active_and_removed_services(as_barber, cut):
    Service.objects.create(name='Beard trim', duration_minutes=15, price='15.00', is_active=False)
    page = text(as_barber.get('/barber/services/'))
    assert 'Cut' in page and '30 min, $30' in page
    assert 'Removed' in page
    assert 'Beard trim' in page and '15 min, $15' in page


def test_read_client_sees_only_active_services(as_client, cut):
    WeeklyHours.objects.create(weekday=3, opens_at='10:00', closes_at='18:00')
    Service.objects.create(name='Beard trim', duration_minutes=15, price='15.00', is_active=False)
    page = text(as_client.get('/book/'))
    assert '<span class="name">Cut</span>' in page
    assert 'Beard trim' not in page


# Update: changing a duration leaves bookings already made at their original length.

def test_update_duration_keeps_existing_booking_length(as_barber, client_user, cut, frozen_now):
    starts = datetime(2026, 10, 22, 18, 0, tzinfo=UTC)
    booking = Booking.objects.create(client=client_user, service=cut, starts_at=starts, ends_at=datetime(2026, 10, 22, 18, 30, tzinfo=UTC))

    as_barber.post(f'/barber/services/{cut.pk}/edit/', {'name': 'Cut', 'duration_minutes': 45, 'price': '30'})

    cut.refresh_from_db()
    booking.refresh_from_db()
    assert cut.duration_minutes == 45
    assert booking.ends_at - booking.starts_at == datetime(2026, 1, 1, 0, 30) - datetime(2026, 1, 1)


# Delete: removing a service leaves its future bookings active and on the schedule.

def test_delete_keeps_future_bookings_active_and_listed(as_barber, as_client, client_user, cut, frozen_now):
    WeeklyHours.objects.create(weekday=3, opens_at='10:00', closes_at='18:00')
    booking = Booking.objects.create(
        client=client_user, service=cut,
        starts_at=datetime(2026, 10, 22, 18, 0, tzinfo=UTC), ends_at=datetime(2026, 10, 22, 18, 30, tzinfo=UTC),
    )

    as_barber.post(f'/barber/services/{cut.pk}/remove/')

    booking.refresh_from_db()
    assert booking.status == Booking.Status.ACTIVE
    assert '2:00pm to 2:30pm, cut' in text(as_client.get('/appointments/'))
    assert '<span class="name">Cut</span>' not in text(as_client.get('/book/'))


# Break attempts from D08 §3 that were fixed: the barber changes or removes a service
# while a client is on the confirm page.

def test_length_changed_while_client_confirms_books_nothing(as_barber, as_client, cut, frozen_now):
    WeeklyHours.objects.create(weekday=3, opens_at='10:00', closes_at='18:00')
    start = '2026-10-22T18:00:00+00:00'
    assert 'name="minutes" value="30"' in text(as_client.get('/book/confirm/', {'service': cut.pk, 'start': start}))

    as_barber.post(f'/barber/services/{cut.pk}/edit/', {'name': 'Cut', 'duration_minutes': 45, 'price': '30'})
    response = as_client.post('/book/confirm/', {'service': cut.pk, 'start': start, 'minutes': '30'})

    assert response.status_code == 409
    assert 'A cut is now 45 minutes, not 30.' in text(response)
    assert not Booking.appointments.exists()


def test_service_removed_while_client_confirms_says_so(as_barber, as_client, cut, frozen_now):
    WeeklyHours.objects.create(weekday=3, opens_at='10:00', closes_at='18:00')
    start = '2026-10-22T18:00:00+00:00'

    as_barber.post(f'/barber/services/{cut.pk}/remove/')
    response = as_client.post('/book/confirm/', {'service': cut.pk, 'start': start, 'minutes': '30'})

    assert response.status_code == 409
    assert 'That service isn\'t offered any more.' in text(response)
    assert not Booking.appointments.exists()
