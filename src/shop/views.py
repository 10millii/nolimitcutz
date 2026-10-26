from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.models import User

from .access import role_required
from .forms import HoursForm, ServiceForm
from .models import Service, WeeklyHours

barber_only = role_required(User.Role.BARBER)
client_only = role_required(User.Role.CLIENT)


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


@client_only
def book(request):
    # Picking a day and a time is US-03. Until then this page shows what is offered
    # and when the shop is open, and says plainly when nothing is published (US-05).
    return render(request, 'shop/book.html', {
        'hours': WeeklyHours.objects.all(),
        'services': Service.objects.filter(is_active=True),
    })
