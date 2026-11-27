"""Представления приложения пользователей."""

from django.db.models import Count
from django.shortcuts import render

from .models import User


def users_list(request):
    """Список пользователей с количеством их автомобилей и полисов."""
    users = (
        User.objects
        .annotate(
            cars_count=Count("cars", distinct=True),
            policies_count=Count("policies", distinct=True),
        )
        .order_by("full_name")
    )
    return render(request, "web_users/users_list.html", {"users": users})
