"""Представления приложения пользователей."""

from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count
from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView, TemplateView, UpdateView

from insurance.utils import DataMixin
from .forms import CustomUserCreationForm, UserProfileForm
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


class RegisterView(CreateView):
    form_class = CustomUserCreationForm
    template_name = 'registration/register.html'
    success_url = reverse_lazy('web_users:register_done')


class RegisterDoneView(TemplateView):
    template_name = 'registration/register_done.html'


class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    model = User
    form_class = UserProfileForm
    template_name = 'registration/profile.html'
    success_url = reverse_lazy('web_users:profile')

    def get_object(self, queryset=None):
        return self.request.user
