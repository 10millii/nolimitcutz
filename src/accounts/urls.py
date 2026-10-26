from django.urls import path

from . import views

urlpatterns = [
    path('', views.account, name='account'),
    path('sign-out/', views.sign_out, name='sign_out'),
]
