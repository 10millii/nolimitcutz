"""Success measure 1 and the backlog's MVP demo, end to end through real HTTP requests.

A stranger registers, books a valid slot against the seeded barber, and sees it listed.
The barber closes that day; the stranger sees the booking cancelled; the day offers no times.
"""
from html import unescape

from django.test import Client

from shop.models import Service
from tests.conftest import PASSWORD


def text(response):
    return unescape(response.content.decode())


def test_the_whole_loop(barber_user, frozen_now):
    barber, stranger = Client(), Client()

    # 1. The barber signs in and publishes Tuesday to Saturday hours and one 30 minute cut (US-05).
    barber.post('/', {'sign_in': '', 'in-email': barber_user.email, 'in-password': PASSWORD})
    hours = {}
    for day in range(1, 6):
        hours.update({f'open_{day}': 'on', f'opens_{day}': '10:00', f'closes_{day}': '18:00'})
    assert 'Hours saved' in text(barber.post('/barber/hours/', hours, follow=True))
    assert 'Cut added.' in text(barber.post('/barber/services/add/', {'name': 'Cut', 'duration_minutes': 30, 'price': '30'}, follow=True))
    cut_id = Service.objects.get(name='Cut').pk

    # 2. A stranger registers and is offered real times on a real day (US-03).
    assert stranger.post('/', {'sign_up': '', 'up-name': 'Kofi', 'up-email': 'kofi@example.com', 'up-password': PASSWORD}).url == '/book/'
    times = text(stranger.get('/book/', {'service': cut_id, 'date': '2026-10-22'}))
    assert '>2:00pm<' in times

    # 3. Books Thursday at 2pm; the confirmation says Thursday, the date, and two days away (US-04).
    start = '2026-10-22T18:00:00+00:00'
    booked = stranger.post('/book/confirm/', {'service': cut_id, 'start': start}, follow=True)
    assert '<span class="wd">Thursday</span><span class="date">October 22, 2026</span>' in text(booked)
    assert 'in 2 days' in text(booked)
    assert 'October 22, 2026' in text(stranger.get('/appointments/')).split('<h2>Upcoming</h2>')[1]

    # 4. Something comes up. The barber closes Thursday in one action (US-01).
    assert 'This cancels 1 booking' in text(barber.get('/barber/close/', {'date': '2026-10-22'}))
    assert '1 booking cancelled' in text(barber.post('/barber/close/', {'date': '2026-10-22'}, follow=True))

    # 5. The stranger opens the app and sees it cancelled, without being texted (US-02).
    mine = text(stranger.get('/appointments/'))
    assert 'The barber closed Thursday, October 22, 2026.' in mine
    assert 'Cancelled by the barber on Tuesday, October 20, 2026' in mine

    # And Thursday offers no times any more.
    assert 'The shop is closed on Thursday, October 22, 2026' in text(stranger.get('/book/', {'service': cut_id, 'date': '2026-10-22'}))
