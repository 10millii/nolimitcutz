import pytest
from django.test import Client

from accounts.models import User

PASSWORD = 'correct-horse-battery'


@pytest.fixture
def barber_user(db):
    return User.objects.create_user(
        username='barber@example.com', email='barber@example.com', password=PASSWORD,
        first_name='Barber', role=User.Role.BARBER,
    )


@pytest.fixture
def client_user(db):
    return User.objects.create_user(
        username='dre@example.com', email='dre@example.com', password=PASSWORD,
        first_name='Dre', role=User.Role.CLIENT,
    )


@pytest.fixture
def as_barber(barber_user):
    browser = Client()
    browser.force_login(barber_user)
    return browser


@pytest.fixture
def as_client(client_user):
    browser = Client()
    browser.force_login(client_user)
    return browser
