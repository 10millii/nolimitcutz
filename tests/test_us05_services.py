"""US-05: the barber publishes a service list."""
from decimal import Decimal

import pytest
from django.db import IntegrityError

from shop.models import Service


def test_barber_adds_a_service_with_name_duration_and_price(as_barber):
    response = as_barber.post('/barber/services/add/', {'name': 'Fade', 'duration_minutes': 45, 'price': '40'}, follow=True)

    service = Service.objects.get()
    assert (service.name, service.duration_minutes, service.price) == ('Fade', 45, Decimal('40'))
    page = response.content.decode()
    assert 'Fade added.' in page
    assert '45 min, $40' in page


def test_service_without_a_length_is_refused(as_barber):
    response = as_barber.post('/barber/services/add/', {'name': 'Lineup', 'price': '20'})

    page = response.content.decode()
    assert "The service wasn't added." in page
    assert 'Enter the length in minutes, like 30.' in page
    assert not Service.objects.exists()


def test_barber_edits_a_service(as_barber):
    service = Service.objects.create(name='Cut', duration_minutes=30, price=30)

    as_barber.post(f'/barber/services/{service.pk}/edit/', {'name': 'Cut', 'duration_minutes': 45, 'price': '35'})

    service.refresh_from_db()
    assert (service.duration_minutes, service.price) == (45, Decimal('35'))


def test_removing_a_service_turns_it_off_rather_than_deleting(as_barber):
    service = Service.objects.create(name='Cut', duration_minutes=30, price=30)

    as_barber.post(f'/barber/services/{service.pk}/remove/')

    service.refresh_from_db()
    assert service.is_active is False
    page = as_barber.get('/barber/services/').content.decode()
    assert 'No services clients can pick right now.' in page
    assert '<h2>Removed</h2>' in page


def test_remove_needs_a_post(as_barber):
    service = Service.objects.create(name='Cut', duration_minutes=30, price=30)

    assert as_barber.get(f'/barber/services/{service.pk}/remove/').status_code == 405
    service.refresh_from_db()
    assert service.is_active is True


def test_empty_state_when_no_services(as_barber):
    page = as_barber.get('/barber/services/').content.decode()

    assert "No services yet. Clients can't book until you add at least one." in page


@pytest.mark.parametrize('minutes', [0, 4, 481])
def test_database_refuses_impossible_lengths(db, minutes):
    with pytest.raises(IntegrityError):
        Service.objects.create(name='Bad', duration_minutes=minutes, price=10)
