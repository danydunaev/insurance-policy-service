from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.db.models import Count

from web_policies.models import Policy

from .models import Car, User


class CarInline(admin.TabularInline):
    model = Car
    fields = ('license_plate', 'model')
    extra = 0
    show_change_link = True


class UserPolicyInline(admin.TabularInline):
    model = Policy
    fk_name = 'user'
    fields = ('car', 'company', 'policy_type', 'start_date', 'end_date', 'price')
    autocomplete_fields = ('car',)
    extra = 0
    show_change_link = True


class CarPolicyInline(admin.TabularInline):
    model = Policy
    fk_name = 'car'
    fields = ('user', 'company', 'policy_type', 'start_date', 'end_date', 'price')
    autocomplete_fields = ('user',)
    extra = 0
    show_change_link = True


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    fieldsets = DjangoUserAdmin.fieldsets + (
        ('Данные клиента', {'fields': ('full_name', 'phone')}),
    )
    add_fieldsets = DjangoUserAdmin.add_fieldsets + (
        ('Данные клиента', {'fields': ('full_name', 'phone', 'email')}),
    )
    list_display = (
        'id',
        'username',
        'full_name',
        'phone',
        'email',
        'is_staff',
        'is_active',
        'cars_count',
        'policies_count',
    )
    list_display_links = ('id', 'full_name')
    search_fields = ('username', 'full_name', 'phone', 'email')
    ordering = ('full_name',)
    list_per_page = 25
    inlines = (CarInline, UserPolicyInline)

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            cars_count=Count('cars', distinct=True),
            policies_count=Count('policies', distinct=True),
        )

    @admin.display(description='Автомобилей', ordering='cars_count')
    def cars_count(self, obj):
        return obj.cars_count

    @admin.display(description='Полисов', ordering='policies_count')
    def policies_count(self, obj):
        return obj.policies_count


@admin.register(Car)
class CarAdmin(admin.ModelAdmin):
    list_display = ('id', 'license_plate', 'model', 'owner')
    list_display_links = ('id', 'license_plate')
    search_fields = ('license_plate', 'model', 'owner__full_name')
    list_filter = ('owner',)
    ordering = ('license_plate',)
    list_select_related = ('owner',)
    list_per_page = 25
    inlines = (CarPolicyInline,)
