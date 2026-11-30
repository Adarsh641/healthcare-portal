from django.contrib import admin
from .models import AppointmentSlot, Appointment


@admin.register(AppointmentSlot)
class AppointmentSlotAdmin(admin.ModelAdmin):
    list_display = (
        'facility', 'service', 'appointment_date', 'start_time',
        'end_time', 'booked_count', 'maximum_patients', 'is_active'
    )
    list_filter = ('facility', 'appointment_date', 'is_active', 'service')
    search_fields = ('facility__name', 'service__name')
    date_hierarchy = 'appointment_date'


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = (
        'token_number', 'reference_number', 'facility', 'service',
        'citizen', 'get_appointment_date', 'get_time_window', 'status', 'created_at'
    )
    list_filter = ('status', 'facility', 'slot__appointment_date', 'service')
    search_fields = ('reference_number', 'citizen__username', 'citizen__profile__full_name', 'facility__name')
    readonly_fields = ('reference_number', 'token_number', 'created_at', 'updated_at')
    autocomplete_fields = ('facility', 'citizen', 'slot')

    @admin.display(description='Date')
    def get_appointment_date(self, obj):
        return obj.slot.appointment_date

    @admin.display(description='Slot Time')
    def get_time_window(self, obj):
        return f"{obj.slot.start_time.strftime('%H:%M')} - {obj.slot.end_time.strftime('%H:%M')}"
