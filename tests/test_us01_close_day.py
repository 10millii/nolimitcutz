"""US-01: the barber closes a day and everything on it is cancelled, in one action."""
import threading
from datetime import UTC, date, datetime, time, timedelta
from html import unescape
from unittest import mock

import pytest
from django.db import DatabaseError, connection

from accounts.models import User
from shop import schedule
from shop.models import Booking, Service, WeeklyHours

THURSDAY = date(2026, 10, 22)
NOW = datetime(2026, 10, 20, 12, tzinfo=UTC)  # Tuesday 8:00am Eastern


def eastern(day, hour, minute=0):
    return datetime(2026, 10, day, hour + 4, minute, tzinfo=UTC)


@pytest.fixture
def shop(db):
    for day in (WeeklyHours.Weekday.TUESDAY, WeeklyHours.Weekday.THURSDAY, WeeklyHours.Weekday.FRIDAY):
        WeeklyHours.objects.create(weekday=day, opens_at=time(10), closes_at=time(18))
    return Service.objects.create(name='Cut', duration_minutes=30, price=30)


def make_client(name):
    return User.objects.create_user(username=f'{name}@example.com', password='x', first_name=name.title(), role=User.Role.CLIENT)


def book(client, service, start):
    return Booking.objects.create(client=client, service=service, starts_at=start, ends_at=start + timedelta(minutes=30))


def three_thursday_bookings(service):
    return [book(make_client(n), service, eastern(22, h)) for n, h in (('luis', 11), ('tariq', 14), ('sam', 15))]


# Acceptance criteria


def test_closing_thursday_cancels_all_three_and_offers_no_times(shop):
    bookings = three_thursday_bookings(shop)

    cancelled = schedule.close_day(THURSDAY, now=NOW)

    assert len(cancelled) == 3
    for b in bookings:
        b.refresh_from_db()
        assert (b.status, b.cancelled_by, b.cancelled_at) == (Booking.Status.CANCELLED, Booking.CancelledBy.BARBER, NOW)
    assert schedule.open_starts(THURSDAY, shop, now=NOW) == []


def test_client_booking_page_offers_nothing_on_a_closed_day(as_client, shop, frozen_now):
    schedule.close_day(THURSDAY, now=frozen_now)

    page = unescape(as_client.get('/book/', {'service': shop.pk, 'date': '2026-10-22'}).content.decode())

    assert 'The shop is closed on Thursday, October 22, 2026' in page
    assert 'until' not in page  # no slot rows at all


def test_closing_a_day_with_no_bookings_succeeds_and_says_nothing_was_cancelled(as_barber, shop, frozen_now):
    response = as_barber.post('/barber/close/', {'date': '2026-10-22'}, follow=True)

    page = unescape(response.content.decode())
    assert response.status_code == 200
    assert 'Thursday is closed' in page
    assert 'Nothing was booked that day, so nothing was cancelled.' in page
    assert schedule.is_closed(THURSDAY)


# Success measure 2: one submit, three cancellations, seen by clients on next load


def test_one_submit_cancels_three_and_each_client_sees_it(as_barber, shop, frozen_now):
    bookings = three_thursday_bookings(shop)

    preview = unescape(as_barber.get('/barber/close/', {'date': '2026-10-22'}).content.decode())
    assert 'This cancels 3 bookings' in preview
    assert 'Close Thursday and cancel 3 bookings' in preview

    response = as_barber.post('/barber/close/', {'date': '2026-10-22'}, follow=True)

    assert '3 bookings cancelled' in unescape(response.content.decode())
    assert Booking.appointments.filter(status=Booking.Status.ACTIVE).count() == 0
    for b in bookings:
        # Not on the client's upcoming list any more. US-02 adds the "Cancelled" section.
        assert b.client.bookings.get().status == Booking.Status.CANCELLED


# PRD rules


def test_past_day_is_refused_and_nothing_changes(as_barber, shop, frozen_now):
    booking = book(make_client('luis'), shop, eastern(19, 11))

    response = as_barber.post('/barber/close/', {'date': '2026-10-19'})

    assert response.status_code == 400
    assert 'Monday, October 19, 2026 has already passed. Pick today or a later day.' in unescape(response.content.decode())
    booking.refresh_from_db()
    assert booking.status == Booking.Status.ACTIVE
    assert not Booking.objects.filter(kind=Booking.Kind.CLOSURE).exists()


def test_closing_an_already_closed_day_is_refused_without_a_second_closure(as_barber, shop, frozen_now):
    schedule.close_day(THURSDAY, now=frozen_now)

    response = as_barber.post('/barber/close/', {'date': '2026-10-22'})

    assert 'Thursday, October 22, 2026 is already closed.' in unescape(response.content.decode())
    assert Booking.objects.filter(kind=Booking.Kind.CLOSURE).count() == 1


def test_all_or_nothing_if_the_closure_insert_fails(shop):
    """PRD §8.3: if either part fails, neither happens."""
    bookings = three_thursday_bookings(shop)
    real_create = Booking.objects.create

    def fail_on_closure(**kwargs):
        if kwargs.get('kind') == Booking.Kind.CLOSURE:
            raise DatabaseError('disk full')
        return real_create(**kwargs)

    with mock.patch.object(Booking.objects, 'create', side_effect=fail_on_closure), pytest.raises(DatabaseError):
        schedule.close_day(THURSDAY, now=NOW)

    for b in bookings:
        b.refresh_from_db()
        assert b.status == Booking.Status.ACTIVE


def test_closing_today_leaves_appointments_already_over(shop):
    one_pm = eastern(20, 13)
    earlier = book(make_client('luis'), shop, eastern(20, 10))  # 10:00 to 10:30, done
    later = book(make_client('sam'), shop, eastern(20, 15))

    cancelled = schedule.close_day(date(2026, 10, 20), now=one_pm)

    assert [b.pk for b in cancelled] == [later.pk]
    earlier.refresh_from_db()
    assert earlier.status == Booking.Status.ACTIVE
    assert schedule.open_starts(date(2026, 10, 20), shop, now=one_pm) == []


def test_closing_one_day_leaves_the_next_day_alone(shop):
    friday = book(make_client('luis'), shop, eastern(23, 11))

    schedule.close_day(THURSDAY, now=NOW)

    friday.refresh_from_db()
    assert friday.status == Booking.Status.ACTIVE
    assert schedule.open_starts(date(2026, 10, 23), shop, now=NOW) != []


def test_closing_across_the_dst_change_covers_the_whole_25_hour_day(shop):
    WeeklyHours.objects.create(weekday=WeeklyHours.Weekday.SUNDAY, opens_at=time(10), closes_at=time(18))
    late = datetime(2026, 11, 2, 4, 30, tzinfo=UTC)  # 11:30pm EST Sunday Nov 1
    booking = Booking.objects.create(client=make_client('luis'), service=shop, starts_at=late, ends_at=late + timedelta(minutes=20))

    schedule.close_day(date(2026, 11, 1), now=NOW)

    booking.refresh_from_db()
    assert booking.status == Booking.Status.CANCELLED


def test_client_cannot_close_a_day(as_client, shop, frozen_now):
    booking = three_thursday_bookings(shop)[0]

    assert as_client.post('/barber/close/', {'date': '2026-10-22'}).status_code == 403
    booking.refresh_from_db()
    assert booking.status == Booking.Status.ACTIVE
    assert not schedule.is_closed(THURSDAY)


def test_garbage_date_is_an_error_not_a_crash(as_barber, shop, frozen_now):
    response = as_barber.get('/barber/close/', {'date': 'tomorrow-ish'})

    assert 'Pick a day from the calendar.' in response.content.decode()


# ADR 0004: closing and booking at the same moment


@pytest.mark.django_db(transaction=True)
def test_booking_and_closing_at_the_same_moment_never_leaves_an_active_booking_on_a_closed_day(monkeypatch):
    for day in (WeeklyHours.Weekday.THURSDAY,):
        WeeklyHours.objects.create(weekday=day, opens_at=time(10), closes_at=time(18))
    service = Service.objects.create(name='Cut', duration_minutes=30, price=30)
    client = make_client('dre')
    barrier = threading.Barrier(2, timeout=10)
    outcomes = {}

    # Hold the client right after their validity check, and the barber right after
    # choosing what to cancel, so the two writes genuinely overlap.
    real_open_starts = schedule.open_starts
    real_to_cancel = schedule.appointments_to_cancel
    held = {'client': False, 'barber': False}

    def client_checks_then_waits(*args, **kwargs):
        starts = real_open_starts(*args, **kwargs)
        if threading.current_thread().name == 'client' and not held['client']:
            held['client'] = True
            barrier.wait()
        return starts

    def barber_selects_then_waits(*args, **kwargs):
        if threading.current_thread().name == 'barber' and not held['barber']:
            held['barber'] = True
            barrier.wait()
        return real_to_cancel(*args, **kwargs)

    monkeypatch.setattr(schedule, 'open_starts', client_checks_then_waits)
    monkeypatch.setattr(schedule, 'appointments_to_cancel', barber_selects_then_waits)

    def run(name, fn):
        try:
            fn()
            outcomes[name] = 'ok'
        except Exception as error:  # noqa: BLE001 - the outcome is what's under test
            outcomes[name] = type(error).__name__
        finally:
            connection.close()

    threads = [
        threading.Thread(name='client', target=run, args=('client', lambda: schedule.book_appointment(client, service, eastern(22, 14), now=NOW))),
        threading.Thread(name='barber', target=run, args=('barber', lambda: schedule.close_day(THURSDAY, now=NOW))),
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert outcomes['barber'] == 'ok'
    assert outcomes['client'] in ('ok', 'SlotTaken')
    assert schedule.is_closed(THURSDAY)
    assert not Booking.appointments.filter(status=Booking.Status.ACTIVE).exists()
