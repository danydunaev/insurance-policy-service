"""Классовые представления приложения страховых полисов."""

from datetime import date, timedelta

from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.db.models import Avg, Count, Max, Min, Q, Sum
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DetailView, ListView, TemplateView
from django.views.generic.edit import UpdateView

from insurance.utils import DataMixin
from web_users.models import User

from .forms import PolicyFilterForm, PolicyForm
from .models import Policy


class PolicyListView(LoginRequiredMixin, DataMixin, ListView):
    model = Policy
    template_name = 'web_policies/policy_list.html'
    context_object_name = 'policies'
    title_page = 'Полисы'
    extra_context = {
        'page_description': 'Поиск и фильтрация страховых полисов',
    }

    def paginate_queryset(self, queryset, page_size):
        paginator = self.get_paginator(
            queryset,
            page_size,
            orphans=self.get_paginate_orphans(),
            allow_empty_first_page=self.get_allow_empty(),
        )
        page_obj = paginator.get_page(
            self.request.GET.get(self.page_kwarg),
        )
        return (
            paginator,
            page_obj,
            page_obj.object_list,
            page_obj.has_other_pages(),
        )

    def get_queryset(self):
        self.form = PolicyFilterForm(
            self.request.GET,
            user=self.request.user,
        )
        self.filter_valid = self.form.is_valid()
        policies = super().get_queryset()
        if not (
            self.request.user.has_perm('web_policies.view_policy')
            or self.request.user.has_perm('web_policies.change_policy')
        ):
            policies = policies.filter(user=self.request.user)
        if self.filter_valid:
            filters = self.form.cleaned_data
            self.search = filters['q'].strip()
            self.company = filters['company']
            self.policy_type = filters['type']
            self.status = filters['status']
            self.sort = filters['sort'] or 'end_date'
            if filters['car']:
                policies = policies.filter(car=filters['car'])
            if filters['end_date_from']:
                policies = policies.filter(
                    end_date__gte=filters['end_date_from'],
                )
            if filters['end_date_to']:
                policies = policies.filter(
                    end_date__lte=filters['end_date_to'],
                )
        else:
            self.search = ''
            self.company = ''
            self.policy_type = ''
            self.status = ''
            self.sort = ''

        policies = policies.select_related('user', 'car')
        if self.filter_valid and self.search:
            policies = policies.filter(
                Q(company__icontains=self.search)
                | Q(policy_type__icontains=self.search)
                | Q(user__full_name__icontains=self.search)
                | Q(car__license_plate__icontains=self.search)
            )
        if self.filter_valid and self.company:
            policies = policies.filter(company__iexact=self.company)
        if self.filter_valid and self.policy_type:
            policies = policies.filter(policy_type__iexact=self.policy_type)

        today = date.today()
        if self.filter_valid and self.status == 'cancelled':
            policies = policies.filter(is_cancelled=True)
        elif self.filter_valid and self.status == 'expired':
            policies = policies.filter(
                is_cancelled=False,
                end_date__lt=today,
            )
        elif self.filter_valid and self.status == 'expiring':
            policies = policies.filter(
                is_cancelled=False,
                end_date__gte=today,
                end_date__lte=today + timedelta(days=30),
            )
        elif self.filter_valid and self.status == 'active':
            policies = policies.filter(
                is_cancelled=False,
                end_date__gt=today + timedelta(days=30),
            )

        sort_fields = {
            'end_date': 'end_date',
            '-end_date': '-end_date',
            'company': 'company',
            'price': 'price',
            '-price': '-price',
        }
        return policies.order_by(
            sort_fields.get(self.sort, 'end_date'),
            'pk',
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'form': self.form,
            'total_count': context['paginator'].count,
            'search': self.search,
            'company': self.company,
            'policy_type': self.policy_type,
            'status': self.status,
            'sort': self.sort,
        })
        return context


class PoliciesByUserView(PolicyListView):
    title_page = 'Полисы владельца'

    def get_queryset(self):
        if (
            self.request.user.pk != int(self.kwargs['user_id'])
            and not (
                self.request.user.has_perm('web_policies.view_policy')
                or self.request.user.has_perm('web_policies.change_policy')
            )
        ):
            raise Http404
        self.selected_user = get_object_or_404(
            User,
            pk=self.kwargs['user_id'],
        )
        return super().get_queryset().filter(user=self.selected_user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['selected_user'] = self.selected_user
        return context


class PolicyDetailView(LoginRequiredMixin, DataMixin, DetailView):
    model = Policy
    template_name = 'web_policies/policy_detail.html'
    context_object_name = 'policy'
    pk_url_kwarg = 'policy_id'

    def get_queryset(self):
        policies = super().get_queryset().select_related('user', 'car')
        if not (
            self.request.user.has_perm('web_policies.view_policy')
            or self.request.user.has_perm('web_policies.change_policy')
        ):
            policies = policies.filter(user=self.request.user)
        return policies

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return self.get_mixin_context(
            context,
            title=f'Полис №{self.object.pk}',
        )


class PolicyCreateView(LoginRequiredMixin, DataMixin, CreateView):
    model = Policy
    form_class = PolicyForm
    template_name = 'web_policies/policy_form.html'
    context_object_name = 'policy'
    title_page = 'Создание полиса'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.user = self.request.user
        messages.success(self.request, 'Страховой полис создан.')
        return super().form_valid(form)

    def get_success_url(self):
        return reverse(
            'web_policies:policy_detail',
            kwargs={'policy_id': self.object.pk},
        )


class PolicyUpdateView(LoginRequiredMixin, DataMixin, UpdateView):
    model = Policy
    form_class = PolicyForm
    template_name = 'web_policies/policy_form.html'
    context_object_name = 'policy'
    pk_url_kwarg = 'policy_id'
    title_page = 'Редактирование полиса'

    def get_queryset(self):
        policies = super().get_queryset().select_related('user', 'car')
        if not self.request.user.has_perm('web_policies.change_policy'):
            policies = policies.filter(user=self.request.user)
        return policies

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.object.user
        return kwargs

    def form_valid(self, form):
        messages.success(self.request, 'Изменения полиса сохранены.')
        return super().form_valid(form)

    def get_success_url(self):
        return reverse(
            'web_policies:policy_detail',
            kwargs={'policy_id': self.object.pk},
        )


class PolicyStatisticsView(DataMixin, TemplateView):
    template_name = 'web_policies/statistics.html'
    title_page = 'Статистика по полисам'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'general': Policy.objects.aggregate(
                total_policies=Count('pk'),
                total_price=Sum('price'),
                avg_price=Avg('price'),
                min_price=Min('price'),
                max_price=Max('price'),
            ),
            'by_company': (
                Policy.objects
                .values('company')
                .annotate(cnt=Count('pk'), total=Sum('price'))
                .order_by('-total', 'company')
            ),
            'by_type': (
                Policy.objects
                .values('policy_type')
                .annotate(cnt=Count('pk'))
                .order_by('-cnt', 'policy_type')
            ),
        })
        return context


@login_required
@require_POST
def policy_cancel(request, policy_id):
    policies = Policy.objects.all()
    if not request.user.has_perm('web_policies.cancel_any_policy'):
        policies = policies.filter(user=request.user)
    policy = get_object_or_404(policies, pk=policy_id)
    if not policy.is_cancelled:
        policy.is_cancelled = True
        policy.save(update_fields=('is_cancelled',))
        messages.success(request, 'Полис отменён.')
    return redirect('web_policies:policy_detail', policy_id=policy.pk)
