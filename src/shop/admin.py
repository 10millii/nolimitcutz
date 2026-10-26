from django.contrib import admin

from .models import Service, WeeklyHours

admin.site.register(WeeklyHours)
admin.site.register(Service)
