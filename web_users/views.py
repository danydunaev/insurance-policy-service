"""Представления приложения пользователей."""

from django.db.models import Count
from django.views.generic import ListView

from insurance.utils import DataMixin
from .models import User


class UserListView(DataMixin, ListView):
    model = User
    template_name = 'web_users/users_list.html'
    context_object_name = 'users'
    title_page = 'Пользователи'
    paginate_by = None

    def get_queryset(self):
        return (
            User.objects
            .annotate(
                cars_count=Count("cars", distinct=True),
                policies_count=Count("policies", distinct=True),
            )
            .order_by("full_name")
        )
