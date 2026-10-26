"""Sign in, create account, sign out, and the barber seed command (PRD §3)."""
from html import unescape

import pytest
from django.core.management import CommandError, call_command

from accounts.models import User
from tests.conftest import PASSWORD


def test_new_client_signs_up_and_lands_on_booking(client, db):
    response = client.post('/', {
        'sign_up': '', 'up-name': 'Sam', 'up-email': 'Sam@Example.com', 'up-password': PASSWORD,
    })

    assert response.status_code == 302 and response.url == '/book/'
    user = User.objects.get(username='sam@example.com')
    assert user.role == User.Role.CLIENT
    assert user.first_name == 'Sam'


def test_duplicate_email_is_refused(client, client_user):
    response = client.post('/', {
        'sign_up': '', 'up-name': 'Dre', 'up-email': 'DRE@example.com', 'up-password': PASSWORD,
    })

    page = response.content.decode()
    assert "Your account wasn't created." in page
    assert 'already exists' in page
    assert User.objects.count() == 1


def test_short_password_is_refused(client, db):
    response = client.post('/', {'sign_up': '', 'up-name': 'Sam', 'up-email': 'sam@example.com', 'up-password': 'short'})

    assert 'too short' in response.content.decode()
    assert not User.objects.exists()


@pytest.mark.parametrize('user_fixture,home', [('client_user', '/book/'), ('barber_user', '/barber/hours/')])
def test_sign_in_sends_each_role_home(client, request, user_fixture, home):
    user = request.getfixturevalue(user_fixture)

    response = client.post('/', {'sign_in': '', 'in-email': user.email.upper(), 'in-password': PASSWORD})

    assert response.status_code == 302 and response.url == home


def test_wrong_password_says_so(client, client_user):
    response = client.post('/', {'sign_in': '', 'in-email': 'dre@example.com', 'in-password': 'wrong-password'})

    assert "That email and password don't match." in unescape(response.content.decode())


def test_sign_in_does_not_redirect_off_site(client, client_user):
    response = client.post('/?next=https://evil.example.com/', {
        'sign_in': '', 'in-email': 'dre@example.com', 'in-password': PASSWORD,
    })

    assert response.url == '/book/'


def test_sign_out_needs_a_post(as_client):
    assert as_client.get('/sign-out/').status_code == 405
    assert as_client.post('/sign-out/').url == '/'
    assert as_client.get('/book/').status_code == 302


def test_create_barber_command(db, monkeypatch):
    monkeypatch.setenv('BARBER_PASSWORD', PASSWORD)

    call_command('create_barber', email='Shop@Example.com', name='Barber')

    barber = User.objects.get(username='shop@example.com')
    assert barber.role == User.Role.BARBER


def test_there_is_only_one_barber(barber_user, monkeypatch):
    monkeypatch.setenv('BARBER_PASSWORD', PASSWORD)

    with pytest.raises(CommandError, match='already exists'):
        call_command('create_barber', email='second@example.com', name='Second')
