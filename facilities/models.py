from django.db import models
from django.contrib.auth.models import User


class Facility(models.Model):
    FACILITY_TYPE_CHOICES = [
        ('Sub-Centre', 'Sub-Centre'),
        ('PHC', 'Primary Health Centre (PHC)'),
        ('CHC', 'Community Health Centre (CHC)'),
        ('District Hospital', 'District Hospital'),
        ('Government Hospital', 'Government Hospital'),
    ]

    name = models.CharField(max_length=255)
    facility_type = models.CharField(max_length=50, choices=FACILITY_TYPE_CHOICES)
    address = models.TextField()
    village = models.CharField(max_length=150, blank=True)
    block = models.CharField(max_length=150, blank=True)
    district = models.CharField(max_length=150)
    state = models.CharField(max_length=100, default='India')
    pincode = models.CharField(max_length=10)
    contact_number = models.CharField(max_length=25)
    operating_hours = models.CharField(max_length=200, default='24x7 Emergency / 9:00 AM - 4:00 PM OPD')
    description = models.TextField(blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Healthcare Facility'
        verbose_name_plural = 'Healthcare Facilities'
        ordering = ['district', 'name']

    def __str__(self):
        return f"{self.name} ({self.facility_type}) - {self.district}"

    @property
    def latest_availability(self):
        return self.availability_updates.order_by('-updated_at').first()

    @property
    def accessibility_features(self):
        return getattr(self, 'accessibility', None)


class Service(models.Model):
    name = models.CharField(max_length=150, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class FacilityService(models.Model):
    STATUS_CHOICES = [
        ('Available', 'Available'),
        ('Limited', 'Limited'),
        ('Unavailable', 'Unavailable'),
    ]

    facility = models.ForeignKey(Facility, on_delete=models.CASCADE, related_name='facility_services')
    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='facility_services')
    availability_status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Available')
    notes = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('facility', 'service')
        verbose_name = 'Facility Service'
        verbose_name_plural = 'Facility Services'

    def __str__(self):
        return f"{self.service.name} @ {self.facility.name}: {self.availability_status}"


class AccessibilityFeature(models.Model):
    facility = models.OneToOneField(Facility, on_delete=models.CASCADE, related_name='accessibility')
    ramp_available = models.BooleanField(default=False)
    wheelchair_accessible = models.BooleanField(default=False)
    accessible_toilet = models.BooleanField(default=False)
    parking_available = models.BooleanField(default=False)
    waiting_area = models.BooleanField(default=True)
    notes = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Accessibility Feature'
        verbose_name_plural = 'Accessibility Features'

    def __str__(self):
        return f"Accessibility Features for {self.facility.name}"


class AvailabilityUpdate(models.Model):
    STATUS_CHOICES = [
        ('Available', 'Available'),
        ('Limited', 'Limited'),
        ('Unavailable', 'Unavailable'),
    ]

    facility = models.ForeignKey(Facility, on_delete=models.CASCADE, related_name='availability_updates')
    medicine_status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Available')
    bed_status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Available')
    staff_status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Available')
    average_wait_time = models.CharField(max_length=100, default='15-30 minutes')
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='availability_updates')
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']
        verbose_name = 'Availability Update'
        verbose_name_plural = 'Availability Updates'

    def __str__(self):
        return f"Update for {self.facility.name} at {self.updated_at.strftime('%Y-%m-%d %H:%M')}"
