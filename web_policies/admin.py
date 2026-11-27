from django.contrib import admin

from .models import Policy


@admin.register(Policy)
class PolicyAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'company',
        'policy_type',
        'user',
        'car',
        'start_date',
        'end_date',
        'price',
        'status',
    )
    list_display_links = ('id', 'company')
    search_fields = (
        'company',
        'policy_type',
        'user__full_name',
        'car__license_plate',
    )
    list_filter = (
        'company',
        'policy_type',
        'start_date',
        'end_date',
        'is_cancelled',
    )
    ordering = ('end_date', 'pk')
    date_hierarchy = 'end_date'
    list_select_related = ('user', 'car')
    autocomplete_fields = ('user', 'car')
    list_per_page = 25

    @admin.display(description='Статус', ordering='end_date')
    def status(self, obj):
        return obj.get_status()
