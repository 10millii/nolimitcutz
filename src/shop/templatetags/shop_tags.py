from datetime import date, datetime, timedelta

from django import template

from shop.schedule import shop_date_of, shop_today, shop_tz

register = template.Library()


def _local(value):
    """Instants are stored in UTC; show them in shop time. This is the display edge."""
    return value.astimezone(shop_tz()) if isinstance(value, datetime) else value


@register.filter
def clock(value):
    """A wall-clock time the way the prototype writes it: 10:00am, 6:00pm, 12:30pm.

    Takes a time of day, or a UTC instant (converted to shop time first).
    """
    if value is None:
        return ''
    value = _local(value)
    hour = value.hour % 12 or 12
    return f'{hour}:{value.minute:02d}{"am" if value.hour < 12 else "pm"}'


@register.filter
def money(value):
    """$30 for whole dollars, $27.50 otherwise."""
    if value is None:
        return ''
    return f'${value:.0f}' if value == int(value) else f'${value:.2f}'


@register.filter
def full_date(value):
    """Thursday, October 22, 2026. Never 10/22, never a bare weekday (PRD §8.6)."""
    if value is None:
        return ''
    value = _local(value)
    return f'{value:%A}, {value:%B} {value.day}, {value.year}'


@register.filter
def weekday(value):
    return f'{_local(value):%A}' if value is not None else ''


@register.filter
def month_day_year(value):
    """October 22, 2026: the date line under the big weekday on a plate."""
    if value is None:
        return ''
    value = _local(value)
    return f'{value:%B} {value.day}, {value.year}'


@register.filter
def booking_date(value):
    """The only way to print a booking time (US-04): 2:00pm on Thursday, October 22, 2026."""
    if value is None:
        return ''
    return f'{clock(value)} on {full_date(value)}'


@register.filter
def iso_date(value):
    return value.isoformat() if isinstance(value, date) else ''


@register.filter
def add_minutes(value, minutes):
    return value + timedelta(minutes=int(minutes)) if value is not None else None


@register.filter
def shop_date(value):
    """The shop-local calendar date of a UTC instant."""
    return _local(value).date() if isinstance(value, datetime) else value


@register.filter
def days_away(value):
    """today, tomorrow, in 9 days: whole calendar days in shop time (PRD §8.6)."""
    if value is None:
        return ''
    days = (shop_date_of(value) - shop_today()).days
    if days == 0:
        return 'today'
    if days == 1:
        return 'tomorrow'
    if days > 1:
        return f'in {days} days'
    if days == -1:
        return 'yesterday'
    return f'{-days} days ago'
