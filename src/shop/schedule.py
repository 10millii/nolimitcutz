"""The edge between the database and the pure slot function.

Shop-local dates and wall-clock hours become UTC instants here (the day window adapter,
architecture §4). Booking inserts happen here too, and double booking is left entirely to
the database's exclusion constraint (ADR 0002).
"""
from calendar import monthrange
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.conf import settings
from django.db import IntegrityError, OperationalError, transaction
from django.utils import timezone

from .models import Booking, Service, WeeklyHours
from .slots import Interval, candidate_starts

SLOT_STEP = timedelta(minutes=15)  # PRD §8.13
BUFFER = timedelta(0)  # ADR 0005: the parameter exists, nothing sets it until US-09
EXCLUSION_VIOLATION = '23P01'
DEADLOCK = '40P01'


def shop_tz() -> ZoneInfo:
    return ZoneInfo(settings.SHOP_TIMEZONE)


def shop_today(now: datetime | None = None) -> date:
    return (now or timezone.now()).astimezone(shop_tz()).date()


def shop_date_of(instant: datetime) -> date:
    return instant.astimezone(shop_tz()).date()


def one_month_after(day: date) -> date:
    """Same day next month, or that month's last day if it is shorter (Jan 31 -> Feb 28)."""
    year, month = (day.year + 1, 1) if day.month == 12 else (day.year, day.month + 1)
    return date(year, month, min(day.day, monthrange(year, month)[1]))


def bookable_range(now: datetime | None = None) -> tuple[date, date]:
    """First and last shop-local day a client may book, inclusive (PRD §8.11)."""
    today = shop_today(now)
    return today, one_month_after(today)


def local_day_span(day: date, tz: ZoneInfo) -> Interval:
    """The UTC instants where a shop-local day starts and ends. 23 or 25 hours on DST days."""
    start = datetime.combine(day, time(0), tzinfo=tz)
    end = datetime.combine(day + timedelta(days=1), time(0), tzinfo=tz)
    return start.astimezone(UTC), end.astimezone(UTC)


def day_windows(day: date, hours: WeeklyHours | None, tz: ZoneInfo) -> list[Interval]:
    """The day's working window in UTC, or nothing if the shop doesn't open that weekday."""
    if hours is None:
        return []
    opens = datetime.combine(day, hours.opens_at, tzinfo=tz).astimezone(UTC)
    closes = datetime.combine(day, hours.closes_at, tzinfo=tz).astimezone(UTC)
    return [(opens, closes)]


def hours_for(day: date) -> WeeklyHours | None:
    return WeeklyHours.objects.filter(weekday=day.weekday()).first()


def active_rows_on(day: date):
    span_start, span_end = local_day_span(day, shop_tz())
    return Booking.objects.filter(status=Booking.Status.ACTIVE, starts_at__lt=span_end, ends_at__gt=span_start)


def is_closed(day: date) -> bool:
    """The barber closed this date (US-01). A weekday with no hours is "not open", not closed."""
    return active_rows_on(day).filter(kind=Booking.Kind.CLOSURE).exists()


def open_starts(day: date, service: Service, now: datetime | None = None) -> list[datetime]:
    """Start times a client can pick for this service on this shop-local day."""
    now = now or timezone.now()
    first, last = bookable_range(now)
    if not first <= day <= last:
        return []
    windows = day_windows(day, hours_for(day), shop_tz())
    busy = list(active_rows_on(day).values_list('starts_at', 'ends_at'))
    return candidate_starts(
        windows, busy, timedelta(minutes=service.duration_minutes), SLOT_STEP, not_before=now, buffer=BUFFER,
    )


class NotBookable(Exception):
    """The start was never a valid choice: outside hours, past the horizon, in the past, or tampered."""


class SlotTaken(Exception):
    """Another active row got there first. The database refused the insert."""

    def __init__(self, by_closure: bool):
        super().__init__('closed' if by_closure else 'taken')
        self.by_closure = by_closure


def book_appointment(client, service: Service, starts_at: datetime, now: datetime | None = None) -> Booking:
    """Insert one appointment. Validity is checked here; overlap is left to Postgres.

    The re-run of the slot function is for validity only (architecture §5 step 9). If another
    client takes the slot between that check and the insert, the exclusion constraint
    refuses the insert and this raises SlotTaken.

    When two conflicting inserts run at the same instant, each waits on the other's
    uncommitted row and Postgres aborts one with a deadlock (40P01) rather than an exclusion
    violation (23P01). Integrity still holds. The aborted one retries once: by then the
    winner has committed, so the retry gets the ordinary 23P01 and becomes SlotTaken.
    Must not be called inside an outer transaction, or the retry can't start cleanly.
    """
    if starts_at not in open_starts(shop_date_of(starts_at), service, now):
        raise NotBookable
    ends_at = starts_at + timedelta(minutes=service.duration_minutes)
    for attempt in range(2):
        try:
            with transaction.atomic():
                return Booking.objects.create(
                    kind=Booking.Kind.APPOINTMENT, client=client, service=service, starts_at=starts_at, ends_at=ends_at,
                )
        except OperationalError as error:
            if _sqlstate(error) != DEADLOCK or attempt == 1:
                raise
        except IntegrityError as error:
            if _sqlstate(error) != EXCLUSION_VIOLATION:
                raise
            by_closure = Booking.objects.filter(
                kind=Booking.Kind.CLOSURE, status=Booking.Status.ACTIVE, starts_at__lt=ends_at, ends_at__gt=starts_at,
            ).exists()
            raise SlotTaken(by_closure) from error


def _sqlstate(error):
    return getattr(error.__cause__, 'sqlstate', None)


class DayInPast(Exception):
    """PRD §8.4: a day that has already passed can't be closed."""


class AlreadyClosed(Exception):
    pass


class CloseRaced(Exception):
    """Bookings kept arriving while the day was being closed. Nothing was closed."""


def appointments_to_cancel(day: date, now: datetime | None = None):
    """Active appointments that closing this day would cancel. Ones already over are left alone."""
    now = now or timezone.now()
    span_start, span_end = local_day_span(day, shop_tz())
    return Booking.appointments.filter(
        status=Booking.Status.ACTIVE, starts_at__lt=span_end, ends_at__gt=max(span_start, now),
    ).select_related('client', 'service')


def close_day(day: date, now: datetime | None = None) -> list[Booking]:
    """Close a shop-local day and cancel what is booked on it, all or nothing (PRD §8.3).

    One transaction: cancel the day's active appointments, then insert a closure row
    covering the rest of the day. The exclusion constraint then refuses any appointment
    on it (ADR 0004). If a client's booking lands between the two statements, the closure
    insert conflicts with it; the whole transaction retries once and cancels it too.

    Closing today starts the closure now, not at midnight: appointments that already
    happened today stay as they were.
    """
    now = now or timezone.now()
    if day < shop_today(now):
        raise DayInPast
    if is_closed(day):
        raise AlreadyClosed
    span_start, span_end = local_day_span(day, shop_tz())
    closure_start = max(span_start, now)

    for attempt in range(2):
        try:
            with transaction.atomic():
                cancelled = list(appointments_to_cancel(day, now).select_for_update(of=('self',)))
                Booking.objects.filter(pk__in=[b.pk for b in cancelled]).update(
                    status=Booking.Status.CANCELLED, cancelled_at=now, cancelled_by=Booking.CancelledBy.BARBER,
                )
                Booking.objects.create(kind=Booking.Kind.CLOSURE, starts_at=closure_start, ends_at=span_end)
                return cancelled
        except (IntegrityError, OperationalError) as error:
            if _sqlstate(error) not in (EXCLUSION_VIOLATION, DEADLOCK):
                raise
            if is_closed(day):
                raise AlreadyClosed from error
            if attempt == 1:
                raise CloseRaced from error
