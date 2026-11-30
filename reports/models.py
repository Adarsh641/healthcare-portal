import uuid
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from .validators import validate_report_file


def generate_reference_number():
    date_str = timezone.now().strftime('%Y%m%d')
    unique_suffix = uuid.uuid4().hex[:6].upper()
    return f"PHA-{date_str}-{unique_suffix}"


class ReportCategory(models.Model):
    name = models.CharField(max_length=150, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        verbose_name = 'Report Category'
        verbose_name_plural = 'Report Categories'
        ordering = ['name']

    def __str__(self):
        return self.name


class ServiceReport(models.Model):
    STATUS_NEW = 'New'
    STATUS_UNDER_REVIEW = 'Under Review'
    STATUS_IN_PROGRESS = 'In Progress'
    STATUS_RESOLVED = 'Resolved'
    STATUS_REJECTED = 'Rejected'
    STATUS_CLOSED = 'Closed'

    STATUS_CHOICES = [
        (STATUS_NEW, 'New'),
        (STATUS_UNDER_REVIEW, 'Under Review'),
        (STATUS_IN_PROGRESS, 'In Progress'),
        (STATUS_RESOLVED, 'Resolved'),
        (STATUS_REJECTED, 'Rejected'),
        (STATUS_CLOSED, 'Closed'),
    ]

    reference_number = models.CharField(
        max_length=32,
        unique=True,
        editable=False,
        default=generate_reference_number
    )
    citizen = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='submitted_reports'
    )
    facility = models.ForeignKey(
        'facilities.Facility',
        on_delete=models.CASCADE,
        related_name='reports'
    )
    category = models.ForeignKey(
        ReportCategory,
        on_delete=models.PROTECT,
        related_name='reports'
    )
    description = models.TextField(help_text='Detailed description of the issue or feedback')
    incident_date = models.DateField(default=timezone.now)
    photo = models.FileField(
        upload_to='reports/%Y/%m/',
        blank=True,
        null=True,
        validators=[validate_report_file],
        help_text='Optional image attachment (JPEG, PNG, WebP up to 5MB)'
    )
    status = models.CharField(
        max_length=30,
        choices=STATUS_CHOICES,
        default=STATUS_NEW
    )
    assigned_to = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_reports'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Service Report'
        verbose_name_plural = 'Service Reports'

    def __str__(self):
        return f"[{self.reference_number}] {self.category.name} @ {self.facility.name} ({self.status})"

    def save(self, *args, **kwargs):
        if not self.reference_number:
            self.reference_number = generate_reference_number()
        super().save(*args, **kwargs)

    @property
    def status_badge_class(self):
        mapping = {
            self.STATUS_NEW: 'primary',
            self.STATUS_UNDER_REVIEW: 'warning text-dark',
            self.STATUS_IN_PROGRESS: 'info text-dark',
            self.STATUS_RESOLVED: 'success',
            self.STATUS_REJECTED: 'danger',
            self.STATUS_CLOSED: 'secondary',
        }
        return mapping.get(self.status, 'secondary')


class ReportUpdate(models.Model):
    report = models.ForeignKey(
        ServiceReport,
        on_delete=models.CASCADE,
        related_name='updates'
    )
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='report_updates'
    )
    message = models.TextField()
    is_visible_to_citizen = models.BooleanField(
        default=True,
        help_text='Uncheck to keep as internal staff/admin note'
    )
    old_status = models.CharField(max_length=50, blank=True)
    new_status = models.CharField(max_length=50, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']
        verbose_name = 'Report Update'
        verbose_name_plural = 'Report Updates'

    def __str__(self):
        visibility = "Public" if self.is_visible_to_citizen else "Staff Only"
        return f"Update on {self.report.reference_number} ({visibility}) by {self.updated_by}"


class Notification(models.Model):
    TYPE_REPORT = 'Report Update'
    TYPE_APPOINTMENT = 'Appointment Update'
    TYPE_GENERAL = 'General'

    TYPE_CHOICES = [
        (TYPE_REPORT, 'Report Update'),
        (TYPE_APPOINTMENT, 'Appointment Update'),
        (TYPE_GENERAL, 'General'),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='notifications'
    )
    title = models.CharField(max_length=200)
    message = models.TextField()
    notification_type = models.CharField(
        max_length=30,
        choices=TYPE_CHOICES,
        default=TYPE_GENERAL
    )
    related_report = models.ForeignKey(
        'reports.ServiceReport',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='notifications'
    )
    related_appointment = models.ForeignKey(
        'appointments.Appointment',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='notifications'
    )
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Notification'
        verbose_name_plural = 'Notifications'

    def __str__(self):
        return f"[{self.notification_type}] {self.user.username}: {self.title}"

    @property
    def icon_class(self):
        mapping = {
            self.TYPE_REPORT: 'bi bi-file-earmark-medical-fill text-danger',
            self.TYPE_APPOINTMENT: 'bi bi-calendar2-check-fill text-primary',
            self.TYPE_GENERAL: 'bi bi-info-circle-fill text-info',
        }
        return mapping.get(self.notification_type, 'bi bi-bell-fill text-secondary')

    @property
    def badge_class(self):
        mapping = {
            self.TYPE_REPORT: 'danger-subtle text-danger border-danger-subtle',
            self.TYPE_APPOINTMENT: 'primary-subtle text-primary border-primary-subtle',
            self.TYPE_GENERAL: 'info-subtle text-info border-info-subtle',
        }
        return mapping.get(self.notification_type, 'secondary-subtle text-secondary border')

    def get_target_url(self):
        if self.related_report:
            from django.urls import reverse
            return reverse('reports:report_detail', args=[self.related_report.reference_number])
        elif self.related_appointment:
            from django.urls import reverse
            return reverse('appointments:appointment_detail', args=[self.related_appointment.reference_number])
        return None
