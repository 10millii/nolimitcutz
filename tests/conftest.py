from datetime import UTC, datetime

import pytest
from django.test import Client
from django.utils import timezone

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


# Tuesday, October 20, 2026, 8:00am Eastern. Booking tests run against this clock.
FROZEN_NOW = datetime(2026, 10, 20, 12, 0, tzinfo=UTC)


@pytest.fixture
def frozen_now(monkeypatch):
    monkeypatch.setattr(timezone, 'now', lambda: FROZEN_NOW)
    return FROZEN_NOW
