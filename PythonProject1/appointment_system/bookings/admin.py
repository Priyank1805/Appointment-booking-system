from django.contrib import admin

from .models import Appointment, Service


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = (
        'name',
        'duration_minutes',
    )

    search_fields = ('name',)


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = (
        'user',
        'service',
        'date',
        'time',
        'status',
        'created_at',
    )

    list_filter = (
        'status',
        'service',
        'date',
    )

    search_fields = (
        'user__username',
        'service__name',
    )

    ordering = ('-date', '-time')

    list_select_related = ('user', 'service')

    readonly_fields = (
        'user',
        'service',
        'date',
        'time',
        'status',
        'created_at',
    )

    actions = None

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
