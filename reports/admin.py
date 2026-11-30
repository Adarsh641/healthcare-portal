from django.contrib import admin
from .models import ReportCategory, ServiceReport, ReportUpdate, Notification


class ReportUpdateInline(admin.TabularInline):
    model = ReportUpdate
    extra = 1
    readonly_fields = ('created_at',)


@admin.register(ReportCategory)
class ReportCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'description')
    search_fields = ('name', 'description')


@admin.register(ServiceReport)
class ServiceReportAdmin(admin.ModelAdmin):
    list_display = ('reference_number', 'category', 'facility', 'citizen', 'status', 'assigned_to', 'incident_date', 'created_at')
    list_filter = ('status', 'category', 'facility__facility_type', 'facility__district', 'created_at')
    search_fields = ('reference_number', 'citizen__username', 'citizen__profile__full_name', 'facility__name', 'description')
    readonly_fields = ('reference_number', 'created_at', 'updated_at')
    autocomplete_fields = ('facility', 'assigned_to')
    inlines = [ReportUpdateInline]


@admin.register(ReportUpdate)
class ReportUpdateAdmin(admin.ModelAdmin):
    list_display = ('report', 'updated_by', 'old_status', 'new_status', 'is_visible_to_citizen', 'created_at')
    list_filter = ('is_visible_to_citizen', 'new_status', 'created_at')
    search_fields = ('report__reference_number', 'message', 'updated_by__username')
    readonly_fields = ('created_at',)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'notification_type', 'is_read', 'related_report', 'related_appointment', 'created_at')
    list_filter = ('notification_type', 'is_read', 'created_at')
    search_fields = ('user__username', 'title', 'message')
    readonly_fields = ('created_at',)
    autocomplete_fields = ('user', 'related_report', 'related_appointment')
