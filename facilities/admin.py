from django.contrib import admin
from .models import Facility, Service, FacilityService, AccessibilityFeature, AvailabilityUpdate


class FacilityServiceInline(admin.TabularInline):
    model = FacilityService
    extra = 1
    autocomplete_fields = ('service',)


class AccessibilityFeatureInline(admin.StackedInline):
    model = AccessibilityFeature
    can_delete = False
    max_num = 1


class AvailabilityUpdateInline(admin.TabularInline):
    model = AvailabilityUpdate
    extra = 0
    readonly_fields = ('updated_at',)


@admin.register(Facility)
class FacilityAdmin(admin.ModelAdmin):
    list_display = ('name', 'facility_type', 'district', 'block', 'village', 'pincode', 'contact_number', 'updated_at')
    list_filter = ('facility_type', 'district', 'state')
    search_fields = ('name', 'village', 'block', 'district', 'pincode', 'contact_number')
    inlines = [AccessibilityFeatureInline, FacilityServiceInline, AvailabilityUpdateInline]


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ('name', 'description')
    search_fields = ('name', 'description')


@admin.register(FacilityService)
class FacilityServiceAdmin(admin.ModelAdmin):
    list_display = ('facility', 'service', 'availability_status', 'updated_at')
    list_filter = ('availability_status', 'service', 'facility__facility_type', 'facility__district')
    search_fields = ('facility__name', 'service__name', 'notes')
    autocomplete_fields = ('facility', 'service')


@admin.register(AccessibilityFeature)
class AccessibilityFeatureAdmin(admin.ModelAdmin):
    list_display = ('facility', 'ramp_available', 'wheelchair_accessible', 'accessible_toilet', 'parking_available', 'waiting_area')
    list_filter = ('ramp_available', 'wheelchair_accessible', 'accessible_toilet', 'parking_available', 'waiting_area')
    search_fields = ('facility__name', 'facility__district', 'notes')
    autocomplete_fields = ('facility',)


@admin.register(AvailabilityUpdate)
class AvailabilityUpdateAdmin(admin.ModelAdmin):
    list_display = ('facility', 'medicine_status', 'bed_status', 'staff_status', 'average_wait_time', 'updated_by', 'updated_at')
    list_filter = ('medicine_status', 'bed_status', 'staff_status', 'facility__district')
    search_fields = ('facility__name', 'average_wait_time')
    autocomplete_fields = ('facility',)
