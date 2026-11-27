"""Маршруты приложения web_policies."""

from django.urls import path

from . import views

app_name = 'web_policies'

urlpatterns = [
    path('', views.policies_list, name='policies_list'),
    path('statistics/', views.statistics, name='statistics'),
    path('new/', views.policy_create, name='policy_create'),
    path('by-user/<int:user_id>/', views.policies_by_user, name='by_user'),
    path('<int:policy_id>/edit/', views.policy_edit, name='policy_edit'),
    path('<int:policy_id>/cancel/', views.policy_cancel, name='policy_cancel'),
    path('<int:policy_id>/', views.policy_detail, name='policy_detail'),
]
