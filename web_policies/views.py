"""Представления приложения страховых полисов."""

from datetime import date, timedelta

from django.core.paginator import Paginator
from django.db.models import Avg, Count, Max, Min, Sum, F, Q
from django.shortcuts import get_object_or_404, render

from web_users.models import User

from .models import Policy


def policies_list(request):
    """Список полисов с фильтрацией, поиском, сортировкой и пагинацией."""
    search = request.GET.get("q", "").strip()
    company = request.GET.get("company", "").strip()
    policy_type = request.GET.get("type", "").strip()
    status = request.GET.get("status", "").strip()
    sort = request.GET.get("sort", "end_date")

    policies = Policy.objects.select_related("user", "car")

    if search:
        policies = policies.filter(
            Q(company__icontains=search)
            | Q(policy_type__icontains=search)
            | Q(user__full_name__icontains=search)
            | Q(car__license_plate__icontains=search)
        )
    if company:
        policies = policies.filter(company__iexact=company)
    if policy_type:
        policies = policies.filter(policy_type__iexact=policy_type)

    today = date.today()
    if status == "expired":
        policies = policies.filter(end_date__lt=today)
    elif status == "expiring":
        policies = policies.exclude(end_date__lt=today).filter(
            end_date__gte=today,
            end_date__lte=today + timedelta(days=30),
        )
    elif status == "active":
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
    policies = policies.annotate(
        user_name=F("user__full_name"),
        car_plate=F("car__license_plate"),
        car_model=F("car__model"),
    ).order_by(sort_fields.get(sort, "end_date"), "pk")

    result = []
    for policy in policies:
        result.append({
            "id": policy.pk,
            "company": policy.company,
            "policy_type": policy.policy_type,
            "start_date": policy.start_date,
            "end_date": policy.end_date,
            "price": policy.price,
            "user_name": policy.user_name,
            "car_plate": policy.car_plate,
            "car_model": policy.car_model,
            "status": policy.get_status(today),
        })

    page_obj = Paginator(result, 5).get_page(request.GET.get("page"))
    context = {
        "policies": page_obj,
        "page_obj": page_obj,
        "search": search,
        "company": company,
        "policy_type": policy_type,
        "status": status,
        "sort": sort,
        "companies": (
            Policy.objects.values_list("company", flat=True)
            .distinct()
            .order_by("company")
        ),
        "types": (
            Policy.objects.values_list("policy_type", flat=True)
            .distinct()
            .order_by("policy_type")
        ),
    }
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


def policies_by_user(request, user_id):
    """Полисы конкретного пользователя."""
    get_object_or_404(User, pk=user_id)
    policies = (
        Policy.objects
        .select_related("user", "car")
        .filter(user_id=user_id)
        .order_by("-start_date", "pk")
    )
    result = [{
        "id": policy.pk,
        "company": policy.company,
        "policy_type": policy.policy_type,
        "start_date": policy.start_date,
        "end_date": policy.end_date,
        "price": policy.price,
        "user_name": policy.user.full_name,
        "car_plate": policy.car.license_plate,
        "car_model": policy.car.model,
        "status": policy.get_status(),
    } for policy in policies]
    return render(request, "web_policies/policy_list.html", {
        "policies": result,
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
