from django.conf import settings
from django.contrib.postgres.constraints import ExclusionConstraint
from django.contrib.postgres.fields import DateTimeRangeField, RangeBoundary, RangeOperators
from django.db import models
from django.db.models import F, Func, Q


class WeeklyHours(models.Model):
    """One working window per weekday (PRD §8.14). No row for a weekday means closed.

    Times are local wall-clock times in SHOP_TIMEZONE, not instants. They become UTC
    only when a specific date is turned into a window (architecture §4, day window adapter).
    """

    class Weekday(models.IntegerChoices):
        MONDAY = 0, 'Monday'
        TUESDAY = 1, 'Tuesday'
        WEDNESDAY = 2, 'Wednesday'
        THURSDAY = 3, 'Thursday'
        FRIDAY = 4, 'Friday'
        SATURDAY = 5, 'Saturday'
        SUNDAY = 6, 'Sunday'

    weekday = models.PositiveSmallIntegerField(choices=Weekday.choices, unique=True)
    opens_at = models.TimeField()
    closes_at = models.TimeField()

    class Meta:
        ordering = ['weekday']
        verbose_name_plural = 'weekly hours'
        constraints = [
            models.CheckConstraint(condition=Q(weekday__lte=6), name='weeklyhours_weekday_range'),
            models.CheckConstraint(condition=Q(closes_at__gt=F('opens_at')), name='weeklyhours_closes_after_opens'),
        ]

    def __str__(self):
        return f'{self.get_weekday_display()} {self.opens_at:%H:%M}-{self.closes_at:%H:%M}'


class Service(models.Model):
    """A service the barber offers. Its length decides which start times fit (US-03).

    Removing a service turns it off rather than deleting it, so bookings that already
    used it keep their service (architecture §3).
    """

    name = models.CharField(max_length=60)
    duration_minutes = models.PositiveSmallIntegerField()
    # Shown to clients only. Nothing is ever charged (PRD non-goals: payments).
    price = models.DecimalField(max_digits=6, decimal_places=2)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['id']
        constraints = [
            models.CheckConstraint(condition=Q(duration_minutes__gte=5, duration_minutes__lte=480), name='service_duration_range'),
            models.CheckConstraint(condition=Q(price__gte=0), name='service_price_not_negative'),
        ]

    def __str__(self):
        return self.name


class TsTzRange(Func):
    function = 'TSTZRANGE'
    output_field = DateTimeRangeField()


class AppointmentManager(models.Manager):
    """Booking rows that are appointments, not closures (ADR 0004). Use this, not `objects`,
    anywhere the code means "a client's booking"."""

    def get_queryset(self):
        return super().get_queryset().filter(kind=Booking.Kind.APPOINTMENT)


class Booking(models.Model):
    """Reserved time: a client's appointment, or the barber closing a whole day.

    Both kinds live in one table so one exclusion constraint covers them (ADR 0002, 0004):
    no two active rows may overlap, so an appointment can't land on a closed day and two
    clients can't hold the same time.
    """

    class Kind(models.TextChoices):
        APPOINTMENT = 'appointment', 'Appointment'
        CLOSURE = 'closure', 'Closure'

    class Status(models.TextChoices):
        ACTIVE = 'active', 'Active'
        CANCELLED = 'cancelled', 'Cancelled'

    class CancelledBy(models.TextChoices):
        BARBER = 'barber', 'Barber'
        CLIENT = 'client', 'Client'

    kind = models.CharField(max_length=12, choices=Kind.choices, default=Kind.APPOINTMENT)
    client = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name='bookings')
    service = models.ForeignKey(Service, null=True, blank=True, on_delete=models.PROTECT, related_name='bookings')
    # UTC instants. ends_at is stored, not computed, so editing a service later
    # doesn't change bookings already made (architecture §3).
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancelled_by = models.CharField(max_length=10, choices=CancelledBy.choices, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = models.Manager()
    appointments = AppointmentManager()

    class Meta:
        ordering = ['starts_at']
        indexes = [models.Index(fields=['client', 'starts_at'])]
        constraints = [
            models.CheckConstraint(condition=Q(ends_at__gt=F('starts_at')), name='booking_ends_after_starts'),
            models.CheckConstraint(
                condition=(
                    Q(kind='appointment', client__isnull=False, service__isnull=False)
                    | Q(kind='closure', client__isnull=True, service__isnull=True)
                ),
                name='booking_kind_matches_fields',
            ),
            models.CheckConstraint(
                condition=(
                    Q(status='active', cancelled_at__isnull=True, cancelled_by='')
                    | (Q(status='cancelled', cancelled_at__isnull=False) & ~Q(cancelled_by=''))
                ),
                name='booking_cancellation_recorded',
            ),
            ExclusionConstraint(
                name='booking_no_overlap',
                expressions=[(TsTzRange('starts_at', 'ends_at', RangeBoundary()), RangeOperators.OVERLAPS)],
                condition=Q(status='active'),
            ),
        ]

    def __str__(self):
        return f'{self.kind} {self.starts_at:%Y-%m-%d %H:%M}Z ({self.status})'
