"""Маршруты приложения web_policies."""

from django.urls import path

from . import views

app_name = 'web_policies'

urlpatterns = [
    path('', views.PolicyListView.as_view(), name='policies_list'),
    path(
        'statistics/',
        views.PolicyStatisticsView.as_view(),
        name='statistics',
    ),
    path('new/', views.PolicyCreateView.as_view(), name='policy_create'),
    path(
        'by-user/<int:user_id>/',
        views.PoliciesByUserView.as_view(),
        name='by_user',
    ),
    path(
        '<int:policy_id>/edit/',
        views.PolicyUpdateView.as_view(),
        name='policy_edit',
    ),
    path('<int:policy_id>/cancel/', views.policy_cancel, name='policy_cancel'),
    path(
        '<int:policy_id>/',
        views.PolicyDetailView.as_view(),
        name='policy_detail',
    ),
]
