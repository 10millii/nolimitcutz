"""US-05 from the client's side: what the booking page shows."""
from datetime import time

from shop.models import Service, WeeklyHours


def test_no_hours_shows_a_message_not_an_error(as_client):
    Service.objects.create(name='Cut', duration_minutes=30, price=30)

    response = as_client.get('/book/')

    assert response.status_code == 200
    assert 'No times are published yet.' in response.content.decode()


def test_no_services_shows_a_message_not_an_error(as_client):
    WeeklyHours.objects.create(weekday=WeeklyHours.Weekday.TUESDAY, opens_at=time(10), closes_at=time(18))

    response = as_client.get('/book/')

    assert response.status_code == 200
    assert 'No services are offered yet.' in response.content.decode()


def test_tuesday_10_to_6_offers_times_only_inside_that_window(as_client, frozen_now):
    """US-05 acceptance criterion 1, now that US-03 offers times."""
    WeeklyHours.objects.create(weekday=WeeklyHours.Weekday.TUESDAY, opens_at=time(10), closes_at=time(18))
    cut = Service.objects.create(name='Cut', duration_minutes=30, price=30)

    page = as_client.get(f'/book/?service={cut.pk}&date=2026-10-27').content.decode()

    assert 'Tuesday, October 27, 2026' in page
    assert '>10:00am<' in page
    assert '>5:30pm<' in page
    assert '>9:45am<' not in page
    assert '>6:00pm<' not in page


def test_only_active_services_are_offered(as_client, frozen_now):
    WeeklyHours.objects.create(weekday=WeeklyHours.Weekday.TUESDAY, opens_at=time(10), closes_at=time(18))
    Service.objects.create(name='Fade', duration_minutes=45, price=40)
    Service.objects.create(name='Old style', duration_minutes=30, price=20, is_active=False)

    page = as_client.get('/book/').content.decode()

    assert 'Fade' in page
    assert 'Old style' not in page
