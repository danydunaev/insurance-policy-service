"""Маршруты приложения web_users."""

from django.urls import path
from . import views

app_name = 'web_users'

urlpatterns = [
    path('', views.UserListView.as_view(), name='users_list'),
]
