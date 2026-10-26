from django.db import models
from django.db.models import F, Q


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
