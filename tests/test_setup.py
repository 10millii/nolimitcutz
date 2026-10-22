import pytest
from django.conf import settings
from django.db import connection

from accounts.models import User


def test_database_is_postgres():
    # ADR 0002: the exclusion constraint only exists in Postgres.
    assert connection.vendor == 'postgresql'


def test_timestamps_stored_in_utc():
    assert settings.USE_TZ is True
    assert settings.SHOP_TIMEZONE == 'America/New_York'


@pytest.mark.django_db
def test_new_user_is_a_client_by_default():
    user = User.objects.create_user(username='dre', password='x')
    assert user.role == User.Role.CLIENT
    assert not user.is_barber
