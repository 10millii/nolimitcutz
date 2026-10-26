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


def test_client_sees_published_hours_and_active_services(as_client):
    WeeklyHours.objects.create(weekday=WeeklyHours.Weekday.TUESDAY, opens_at=time(10), closes_at=time(18))
    Service.objects.create(name='Fade', duration_minutes=45, price=40)
    Service.objects.create(name='Old style', duration_minutes=30, price=20, is_active=False)

    page = as_client.get('/book/').content.decode()

    assert 'Tuesday' in page
    assert '10:00am to 6:00pm' in page
    assert 'Monday' not in page
    assert 'Fade' in page
    assert 'Old style' not in page
