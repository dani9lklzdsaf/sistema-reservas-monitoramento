from django.contrib import admin
from .models import Resource, Reservation, ReservationHistory


@admin.register(Resource)
class ResourceAdmin(admin.ModelAdmin):
    list_display = ["name", "resource_type", "is_active", "created_at"]
    list_filter = ["resource_type", "is_active"]
    search_fields = ["name", "description"]


class ReservationHistoryInline(admin.TabularInline):
    model = ReservationHistory
    extra = 0
    readonly_fields = ["action", "timestamp", "notes"]
    can_delete = False


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ["resource", "responsible_name", "reservation_date", "start_time", "end_time", "status"]
    list_filter = ["status", "reservation_date", "resource"]
    search_fields = ["responsible_name", "resource__name"]
    inlines = [ReservationHistoryInline]


@admin.register(ReservationHistory)
class ReservationHistoryAdmin(admin.ModelAdmin):
    list_display = ["reservation", "action", "timestamp"]
    list_filter = ["action"]
    readonly_fields = ["reservation", "action", "timestamp", "notes"]
