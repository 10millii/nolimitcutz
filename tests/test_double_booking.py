"""ADR 0002 and success measure 4: the database, not app code, stops overlapping bookings."""
import threading
from datetime import UTC, datetime, time, timedelta

import pytest
from django.db import IntegrityError, connection, transaction

from accounts.models import User
from shop.models import Booking, Service, WeeklyHours
from shop.schedule import NotBookable, SlotTaken, book_appointment

THU = datetime(2026, 10, 22, tzinfo=UTC)
NOW = datetime(2026, 10, 20, 12, tzinfo=UTC)


def two_pm(minute=0):
    return THU.replace(hour=18, minute=minute)  # 2:00pm Eastern (EDT, UTC-4)


@pytest.fixture
def shop(db):
    WeeklyHours.objects.create(weekday=WeeklyHours.Weekday.THURSDAY, opens_at=time(10), closes_at=time(18))
    return Service.objects.create(name='Cut', duration_minutes=30, price=30)


def make_client(name):
    return User.objects.create_user(username=f'{name}@example.com', password='x', role=User.Role.CLIENT)


def test_overlapping_insert_is_refused_by_postgres(shop):
    dre, sam = make_client('dre'), make_client('sam')
    Booking.objects.create(client=dre, service=shop, starts_at=two_pm(), ends_at=two_pm(30))

    with pytest.raises(IntegrityError), transaction.atomic():
        Booking.objects.create(client=sam, service=shop, starts_at=two_pm(15), ends_at=two_pm(45))


def test_back_to_back_is_allowed(shop):
    dre, sam = make_client('dre'), make_client('sam')
    Booking.objects.create(client=dre, service=shop, starts_at=two_pm(), ends_at=two_pm(30))

    Booking.objects.create(client=sam, service=shop, starts_at=two_pm(30), ends_at=two_pm() + timedelta(hours=1))


def test_cancelled_booking_frees_the_time(shop):
    dre, sam = make_client('dre'), make_client('sam')
    Booking.objects.create(
        client=dre, service=shop, starts_at=two_pm(), ends_at=two_pm(30),
        status=Booking.Status.CANCELLED, cancelled_at=NOW, cancelled_by=Booking.CancelledBy.CLIENT,
    )

    Booking.objects.create(client=sam, service=shop, starts_at=two_pm(), ends_at=two_pm(30))


def close_thursday():
    midnight = THU.replace(hour=4)  # midnight Eastern
    return Booking.objects.create(kind=Booking.Kind.CLOSURE, starts_at=midnight, ends_at=midnight + timedelta(days=1))


def test_closed_day_offers_nothing_to_book(shop):
    close_thursday()

    with pytest.raises(NotBookable):
        book_appointment(make_client('dre'), shop, two_pm(), now=NOW)


def test_database_refuses_an_appointment_on_a_closed_day(shop):
    close_thursday()

    with pytest.raises(IntegrityError), transaction.atomic():
        Booking.objects.create(client=make_client('dre'), service=shop, starts_at=two_pm(), ends_at=two_pm(30))


def test_day_closed_between_check_and_insert_is_reported_as_closed(shop, monkeypatch):
    """ADR 0004's race: the validity check passed, then the barber closed the day."""
    import shop.schedule as schedule

    real_open_starts = schedule.open_starts

    def check_then_barber_closes(*args, **kwargs):
        starts = real_open_starts(*args, **kwargs)
        close_thursday()
        return starts

    monkeypatch.setattr(schedule, 'open_starts', check_then_barber_closes)

    with pytest.raises(SlotTaken) as taken:
        book_appointment(make_client('dre'), shop, two_pm(), now=NOW)

    assert taken.value.by_closure
    assert not Booking.appointments.exists()


def test_database_refuses_a_closure_with_a_client(shop):
    with pytest.raises(IntegrityError), transaction.atomic():
        Booking.objects.create(kind=Booking.Kind.CLOSURE, client=make_client('dre'), starts_at=two_pm(), ends_at=two_pm(30))


def test_database_refuses_cancelled_without_when_and_who(shop):
    with pytest.raises(IntegrityError), transaction.atomic():
        Booking.objects.create(client=make_client('dre'), service=shop, starts_at=two_pm(), ends_at=two_pm(30), status=Booking.Status.CANCELLED)


def test_start_outside_hours_is_not_bookable(shop):
    with pytest.raises(NotBookable):
        book_appointment(make_client('dre'), shop, THU.replace(hour=23), now=NOW)


def test_start_off_the_15_minute_grid_is_not_bookable(shop):
    with pytest.raises(NotBookable):
        book_appointment(make_client('dre'), shop, two_pm(7), now=NOW)


def test_start_beyond_one_month_is_not_bookable(shop):
    with pytest.raises(NotBookable):
        book_appointment(make_client('dre'), shop, two_pm() + timedelta(weeks=5), now=NOW)


@pytest.mark.django_db(transaction=True)
def test_two_simultaneous_confirmations_give_one_booking_and_one_refusal(monkeypatch):
    """Success measure 4. Real threads, real connections, real commits.

    transaction=True is required: the default test wrapper runs everything in one
    transaction on one connection, which would hide the race entirely.
    """
    WeeklyHours.objects.create(weekday=WeeklyHours.Weekday.THURSDAY, opens_at=time(10), closes_at=time(18))
    service = Service.objects.create(name='Cut', duration_minutes=30, price=30)
    clients = [make_client('dre'), make_client('sam')]
    barrier = threading.Barrier(2, timeout=10)
    outcomes = []

    # Hold each thread right after its validity check, so both have seen the slot as free
    # before either inserts. Only the exclusion constraint can then stop the second one.
    import shop.schedule as schedule
    real_open_starts = schedule.open_starts

    def check_then_wait(*args, **kwargs):
        starts = real_open_starts(*args, **kwargs)
        barrier.wait()
        return starts

    monkeypatch.setattr(schedule, 'open_starts', check_then_wait)

    def confirm(client):
        try:
            book_appointment(client, service, two_pm(), now=NOW)
            outcomes.append('booked')
        except SlotTaken:
            outcomes.append('taken')
        finally:
            connection.close()

    threads = [threading.Thread(target=confirm, args=(c,)) for c in clients]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert sorted(outcomes) == ['booked', 'taken']
    assert Booking.appointments.filter(status=Booking.Status.ACTIVE).count() == 1
