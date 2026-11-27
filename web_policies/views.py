"""Представления приложения страховых полисов."""

from datetime import date, timedelta

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Avg, Count, Max, Min, Sum, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from web_users.models import User

from .forms import PolicyFilterForm, PolicyForm
from .models import Policy


def _policy_list_context(request, policies):
    form = PolicyFilterForm(request.GET)
    is_valid = form.is_valid()
    if is_valid:
        filters = form.cleaned_data
        search = filters['q'].strip()
        company = filters['company']
        policy_type = filters['type']
        status = filters['status']
        sort = filters['sort'] or 'end_date'
        if filters['user']:
            policies = policies.filter(user=filters['user'])
        if filters['car']:
            policies = policies.filter(car=filters['car'])
        if filters['end_date_from']:
            policies = policies.filter(end_date__gte=filters['end_date_from'])
        if filters['end_date_to']:
            policies = policies.filter(end_date__lte=filters['end_date_to'])
    else:
        search = company = policy_type = status = sort = ''

    policies = policies.select_related("user", "car")

    if is_valid and search:
        policies = policies.filter(
            Q(company__icontains=search)
            | Q(policy_type__icontains=search)
            | Q(user__full_name__icontains=search)
            | Q(car__license_plate__icontains=search)
        )
    if is_valid and company:
        policies = policies.filter(company__iexact=company)
    if is_valid and policy_type:
        policies = policies.filter(policy_type__iexact=policy_type)

    today = date.today()
    if is_valid and status == "cancelled":
        policies = policies.filter(is_cancelled=True)
    elif is_valid and status == "expired":
        policies = policies.filter(is_cancelled=False)
        policies = policies.filter(end_date__lt=today)
    elif is_valid and status == "expiring":
        policies = policies.filter(is_cancelled=False)
        policies = policies.exclude(end_date__lt=today).filter(
            end_date__gte=today,
            end_date__lte=today + timedelta(days=30),
        )
    elif is_valid and status == "active":
        policies = policies.filter(is_cancelled=False)
        policies = policies.exclude(end_date__lt=today).filter(
            end_date__gt=today + timedelta(days=30),
        )

    sort_fields = {
        "end_date": "end_date",
        "-end_date": "-end_date",
        "company": "company",
        "price": "price",
        "-price": "-price",
    }
    policies = policies.order_by(sort_fields.get(sort, "end_date"), "pk")
    page_obj = Paginator(policies, 5).get_page(request.GET.get("page"))
    return {
        "policies": page_obj,
        "page_obj": page_obj,
        "total_count": page_obj.paginator.count,
        "search": search,
        "form": form,
        "company": company,
        "policy_type": policy_type,
        "status": status,
        "sort": sort,
    }


def policies_list(request):
    """Список полисов с фильтрацией, поиском, сортировкой и пагинацией."""
    context = _policy_list_context(request, Policy.objects.all())
    return render(request, "web_policies/policy_list.html", context)


def policy_detail(request, policy_id):
    """Карточка полиса по идентификатору."""
    policy = get_object_or_404(
        Policy.objects.select_related("user", "car"),
        pk=policy_id,
    )
    return render(
        request,
        "web_policies/policy_detail.html",
        {"policy": policy},
    )


@require_http_methods(['GET', 'POST'])
def policy_create(request):
    form = PolicyForm(
        request.POST if request.method == 'POST' else None,
    )
    if request.method == 'POST' and form.is_valid():
        policy = form.save()
        messages.success(request, 'Страховой полис создан.')
        return redirect('web_policies:policy_detail', policy_id=policy.pk)
    return render(
        request,
        'web_policies/policy_form.html',
        {'form': form, 'page_title': 'Создание полиса'},
    )


@require_http_methods(['GET', 'POST'])
def policy_edit(request, policy_id):
    policy = get_object_or_404(
        Policy.objects.select_related('user', 'car'),
        pk=policy_id,
    )
    form = PolicyForm(
        request.POST if request.method == 'POST' else None,
        instance=policy,
    )
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Изменения полиса сохранены.')
        return redirect('web_policies:policy_detail', policy_id=policy.pk)
    return render(
        request,
        'web_policies/policy_form.html',
        {
            'form': form,
            'policy': policy,
            'page_title': f'Редактирование полиса №{policy.pk}',
        },
    )


@require_POST
def policy_cancel(request, policy_id):
    policy = get_object_or_404(Policy, pk=policy_id)
    if not policy.is_cancelled:
        policy.is_cancelled = True
        policy.save(update_fields=('is_cancelled',))
        messages.success(request, 'Полис отменён.')
    return redirect('web_policies:policy_detail', policy_id=policy.pk)


def policies_by_user(request, user_id):
    """Полисы конкретного пользователя."""
    user = get_object_or_404(User, pk=user_id)
    context = _policy_list_context(
        request,
        Policy.objects.filter(user_id=user.pk),
    )
    return render(request, "web_policies/policy_list.html", {
        **context,
        "selected_user": user,
    })


def statistics(request):
    """Агрегированная статистика по полисам."""
    general = Policy.objects.aggregate(
        total_policies=Count("pk"),
        total_price=Sum("price"),
        avg_price=Avg("price"),
        min_price=Min("price"),
        max_price=Max("price"),
    )
    by_company = (
        Policy.objects
        .values("company")
        .annotate(cnt=Count("pk"), total=Sum("price"))
        .order_by("-total", "company")
    )
    by_type = (
        Policy.objects
        .values("policy_type")
        .annotate(cnt=Count("pk"))
        .order_by("-cnt", "policy_type")
    )
    return render(
        request,
        "web_policies/statistics.html",
        {
            "general": general,
            "by_company": by_company,
            "by_type": by_type,
        },
    )
