from django.urls import path

from . import views

urlpatterns = [
    path('barber/hours/', views.hours, name='hours'),
    path('barber/close/', views.close, name='close'),
    path('barber/close/<str:day>/closed/', views.closed, name='closed'),
    path('barber/services/', views.services, name='services'),
    path('barber/services/add/', views.service_add, name='service_add'),
    path('barber/services/<int:pk>/edit/', views.service_edit, name='service_edit'),
    path('barber/services/<int:pk>/remove/', views.service_remove, name='service_remove'),
    path('book/', views.book, name='book'),
    path('book/confirm/', views.confirm, name='confirm'),
    path('book/<int:pk>/booked/', views.booked, name='booked'),
    path('appointments/', views.appointments, name='appointments'),
]
