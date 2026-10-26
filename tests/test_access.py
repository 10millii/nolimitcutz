"""PRD §8.8: only the barber sets hours and services. Anything else is refused and changes nothing."""
import pytest

from shop.models import Service, WeeklyHours

BARBER_PAGES = ['/barber/hours/', '/barber/services/', '/barber/services/add/']


@pytest.mark.parametrize('url', BARBER_PAGES + ['/book/'])
def test_signed_out_visitor_is_sent_to_sign_in(client, db, url):
    response = client.get(url)

    assert response.status_code == 302
    assert response.url.startswith('/?next=')


@pytest.mark.parametrize('url', BARBER_PAGES)
def test_client_cannot_open_barber_pages(as_client, url):
    response = as_client.get(url)

    assert response.status_code == 403
    assert "You can't open this page" in response.content.decode()


def test_client_cannot_set_hours(as_client):
    as_client.post('/barber/hours/', {'open_1': 'on', 'opens_1': '10:00', 'closes_1': '18:00'})

    assert not WeeklyHours.objects.exists()


def test_client_cannot_add_or_remove_services(as_client):
    service = Service.objects.create(name='Cut', duration_minutes=30, price=30)

    as_client.post('/barber/services/add/', {'name': 'Free cut', 'duration_minutes': 30, 'price': '0'})
    as_client.post(f'/barber/services/{service.pk}/remove/')

    service.refresh_from_db()
    assert service.is_active is True
    assert Service.objects.count() == 1


def test_barber_cannot_open_the_client_booking_page(as_barber):
    assert as_barber.get('/book/').status_code == 403
