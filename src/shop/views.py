from datetime import UTC, date, datetime, timedelta

from django.contrib import messages
from django.db import DatabaseError
from django.utils import timezone
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.models import User

from .access import role_required
from . import schedule
from .forms import HoursForm, ServiceForm
from .models import Booking, Service, WeeklyHours
from .templatetags.shop_tags import booking_date, full_date

barber_only = role_required(User.Role.BARBER)
client_only = role_required(User.Role.CLIENT)

CANCELLED_SHOWN_FOR = timedelta(days=30)


@barber_only
def hours(request):
    form = HoursForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Hours saved. Clients see them now.')
        return redirect('hours')
    return render(request, 'shop/hours.html', {
        'form': form,
        'has_hours': WeeklyHours.objects.exists(),
    })


@barber_only
def services(request):
    return render(request, 'shop/services.html', {
        'services': Service.objects.filter(is_active=True),
        'removed': Service.objects.filter(is_active=False),
    })


@barber_only
def service_add(request):
    return _service_form(request, Service(), 'Add a service', 'Add service', 'added')


@barber_only
def service_edit(request, pk):
    service = get_object_or_404(Service, pk=pk, is_active=True)
    return _service_form(request, service, f'Edit {service.name}', 'Save changes', 'saved')


def _service_form(request, service, heading, button, verb):
    form = ServiceForm(request.POST if request.method == 'POST' else None, instance=service)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'{form.instance.name} {verb}.')
        return redirect('services')
    return render(request, 'shop/service_form.html', {
        'form': form, 'heading': heading, 'button': button, 'verb': verb,
    })


@barber_only
@require_POST
def service_remove(request, pk):
    service = get_object_or_404(Service, pk=pk, is_active=True)
    service.is_active = False
    service.save(update_fields=['is_active'])
    messages.success(request, f'{service.name} removed. Clients can no longer pick it.')
    return redirect('services')


@barber_only
def close(request):
    """US-01. GET picks a day and previews what closing it cancels; POST closes it."""
    params = request.POST if request.method == 'POST' else request.GET
    day = _date_from(params.get('date'))
    context = {'day': day, 'today': schedule.shop_today()}
    if params.get('date') and day is None:
        context['error'] = 'Pick a day from the calendar.'
    elif day and day < context['today']:
        context['error'] = f'{full_date(day)} has already passed. Pick today or a later day.'
    elif day and schedule.is_closed(day):
        context['error'] = f'{full_date(day)} is already closed.'
    elif day and request.method == 'POST':
        try:
            cancelled = schedule.close_day(day)
        except schedule.DayInPast:
            context['error'] = f'{full_date(day)} has already passed. Pick today or a later day.'
        except schedule.AlreadyClosed:
            context['error'] = f'{full_date(day)} is already closed.'
        except schedule.CloseRaced:
            context['error'] = f'Bookings kept arriving for {full_date(day)} while closing it. Nothing was closed. Try again.'
        else:
            request.session['closed_day'] = {'date': day.isoformat(), 'cancelled': len(cancelled)}
            return redirect('closed', day=day.isoformat())
    if day and 'error' not in context:
        context['to_cancel'] = list(schedule.appointments_to_cancel(day))
    return render(request, 'shop/close.html', context, status=400 if 'error' in context and request.method == 'POST' else 200)


@barber_only
def closed(request, day):
    day = _date_from(day)
    if day is None or not schedule.is_closed(day):
        return redirect('close')
    result = request.session.pop('closed_day', None)
    cancelled = result['cancelled'] if result and result['date'] == day.isoformat() else None
    return render(request, 'shop/closed.html', {'day': day, 'cancelled': cancelled})


@client_only
def book(request):
    service = _service_from(request.GET.get('service'))
    return _render_book(request, service, _date_from(request.GET.get('date')))


@client_only
def confirm(request):
    """GET shows the plate and a Book button. POST inserts, and Postgres decides conflicts."""
    if request.method == 'POST':
        return _confirm_post(request)
    service, starts_at = _service_from(request.GET.get('service')), _start_from(request.GET.get('start'))
    if service is None or starts_at is None:
        return redirect('book')
    day = schedule.shop_date_of(starts_at)
    if starts_at not in schedule.open_starts(day, service):
        return _render_book(request, service, day, notice=_gone_notice(starts_at), heading='Pick another time')
    return render(request, 'shop/confirm.html', {
        'service': service, 'starts_at': starts_at,
        'ends_at': starts_at + timedelta(minutes=service.duration_minutes),
        'start_param': starts_at.isoformat(),
    })


def _confirm_post(request):
    """Book, or refuse with a notice saying why and a refreshed list of times."""
    service, starts_at = _service_from(request.POST.get('service')), _start_from(request.POST.get('start'))
    if service is None and starts_at is not None and request.POST.get('service'):
        # The barber removed the service while the client was on this page. D08, Oct 26.
        return _render_book(request, None, schedule.shop_date_of(starts_at), notice=_removed_notice(), heading='Pick another service', status=409)
    if service is None or starts_at is None:
        return redirect('book')
    day = schedule.shop_date_of(starts_at)

    # The barber changed the length while the client was on this page: don't book a
    # length they never saw. Old pages without the field are let through. D08, Oct 26.
    seen = request.POST.get('minutes')
    if seen and seen != str(service.duration_minutes):
        return _render_book(request, service, day, notice=_length_changed_notice(service, seen), heading='Pick another time', status=409)
    try:
        booking = schedule.book_appointment(request.user, service, starts_at)
    except schedule.SlotTaken as taken:
        notice = _closed_notice(day) if taken.by_closure else _taken_notice(starts_at)
        return _render_book(request, service, day, notice=notice, heading='Pick another time', status=409)
    except schedule.NotBookable:
        return _render_book(request, service, day, notice=_gone_notice(starts_at), heading='Pick another time', status=409)
    return redirect('booked', pk=booking.pk)


@client_only
def appointments(request):
    # Error state: if the list can't load, say that this page can't confirm whether
    # anything was cancelled. Silence here is the exact failure the product exists to stop.
    now = timezone.now()
    try:
        mine = Booking.appointments.filter(client=request.user).select_related('service')
        upcoming = list(mine.filter(status=Booking.Status.ACTIVE, ends_at__gt=now))
        # US-02: cancellations stay visible, with when and by whom, for a month after the
        # appointment's time. A cancelled booking never appears in the upcoming list.
        cancelled = list(mine.filter(status=Booking.Status.CANCELLED, ends_at__gt=now - CANCELLED_SHOWN_FOR))
    except DatabaseError:
        return render(request, 'shop/appointments_error.html', status=503)
    return render(request, 'shop/appointments.html', {
        'upcoming': upcoming,
        'cancelled': cancelled,
        # The ones the client must not turn up for: still ahead, and closed by the barber.
        'closed_on_you': [b for b in cancelled if b.ends_at > now and b.cancelled_by == Booking.CancelledBy.BARBER],
    })


@client_only
def booked(request, pk):
    booking = get_object_or_404(Booking.appointments, pk=pk, client=request.user)
    return render(request, 'shop/booked.html', {'booking': booking})


def _gone_notice(starts_at):
    return (f"{booking_date(starts_at)} can't be booked any more.",
            'It may have been taken, or the hours changed. Nothing was booked for you. These times are open.')


def _removed_notice():
    return ('That service isn\'t offered any more.', 'The barber just removed it. Nothing was booked for you.')


def _length_changed_notice(service, seen):
    return (f'A {service.name.lower()} is now {service.duration_minutes} minutes, not {seen}.',
            'The barber just changed it. Nothing was booked for you. These times fit the new length.')


def _taken_notice(starts_at):
    return (f'{booking_date(starts_at)} was just booked by someone else.',
            'It went while you were choosing. Nothing was booked for you. These times are still open.')


def _closed_notice(day):
    return (f'{full_date(day)} was just closed by the barber.', 'Nothing was booked for you. Pick another day.')


def _render_book(request, service, day, notice=None, heading='Book a time', status=200):
    services = list(Service.objects.filter(is_active=True))
    hours = {h.weekday: h for h in WeeklyHours.objects.all()}
    context = {'heading': heading, 'notice': notice, 'services': services, 'has_hours': bool(hours)}
    if not hours or not services:
        return render(request, 'shop/book.html', context, status=status)

    first, last = schedule.bookable_range()
    closed = _closed_dates(first, last)
    open_days = [d for d in _dates(first, last) if d.weekday() in hours and d not in closed]

    if service is None or service not in services:
        service = services[0]
    if day is None or not first <= day <= last:
        day = open_days[0] if open_days else first

    week_start = day - timedelta(days=day.weekday())
    week = [d for d in _dates(max(week_start, first), min(week_start + timedelta(days=6), last)) if d.weekday() in hours]

    if day in closed:
        state, times = 'closed', []
    elif day.weekday() not in hours:
        state, times = 'not_open', []
    else:
        times = schedule.open_starts(day, service)
        state = 'open' if times else 'none_left'

    context.update({
        'service': service, 'day': day, 'state': state, 'times': times,
        'days': [{'date': d, 'closed': d in closed, 'current': d == day} for d in week],
        'week_first': week[0] if week else None, 'week_last': week[-1] if week else None,
        'prev_week': week_start - timedelta(days=7) if week_start > first else None,
        'next_week': week_start + timedelta(days=7) if week_start + timedelta(days=7) <= last else None,
        'next_open_day': next((d for d in open_days if d > day), None),
        'last_day': last,
    })
    return render(request, 'shop/book.html', context, status=status)


def _closed_dates(first, last):
    span_start = schedule.local_day_span(first, schedule.shop_tz())[0]
    span_end = schedule.local_day_span(last, schedule.shop_tz())[1]
    closures = Booking.objects.filter(
        kind=Booking.Kind.CLOSURE, status=Booking.Status.ACTIVE, starts_at__lt=span_end, ends_at__gt=span_start,
    ).values_list('starts_at', flat=True)
    return {schedule.shop_date_of(start) for start in closures}


def _dates(first, last):
    return [first + timedelta(days=n) for n in range((last - first).days + 1)]


def _service_from(value):
    if not value or not value.isdigit():
        return None
    return Service.objects.filter(pk=int(value), is_active=True).first()


def _date_from(value):
    try:
        return date.fromisoformat(value) if value else None
    except ValueError:
        return None


def _start_from(value):
    try:
        start = datetime.fromisoformat(value) if value else None
    except ValueError:
        return None
    if start is None or start.tzinfo is None:
        return None
    return start.astimezone(UTC)
