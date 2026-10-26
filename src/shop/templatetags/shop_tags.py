from django import template

register = template.Library()


@register.filter
def clock(value):
    """A wall-clock time the way the prototype writes it: 10:00am, 6:00pm, 12:30pm."""
    if value is None:
        return ''
    hour = value.hour % 12 or 12
    return f'{hour}:{value.minute:02d}{"am" if value.hour < 12 else "pm"}'


@register.filter
def money(value):
    """$30 for whole dollars, $27.50 otherwise."""
    if value is None:
        return ''
    return f'${value:.0f}' if value == int(value) else f'${value:.2f}'
