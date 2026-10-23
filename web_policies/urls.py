"""Маршруты приложения web_policies."""

from django.urls import path

from . import views

app_name = 'web_policies'

urlpatterns = [
    path('', views.policies_list, name='policies_list'),
    path('statistics/', views.statistics, name='statistics'),
    path('by-user/<int:user_id>/', views.policies_by_user, name='by_user'),
    path('<int:policy_id>/', views.policy_detail, name='policy_detail'),
]