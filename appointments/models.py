import uuid
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


def generate_appointment_reference():
    date_str = timezone.now().strftime('%Y%m%d')
    unique_suffix = uuid.uuid4().hex[:6].upper()
    return f"APT-{date_str}-{unique_suffix}"


class AppointmentSlot(models.Model):
    facility = models.ForeignKey(
        'facilities.Facility',
        on_delete=models.CASCADE,
        related_name='appointment_slots'
    )
    service = models.ForeignKey(
        'facilities.Service',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='appointment_slots',
        help_text='Optional specific service for this slot'
    )
    appointment_date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    maximum_patients = models.PositiveIntegerField(default=10)
    booked_count = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['appointment_date', 'start_time']
        verbose_name = 'Appointment Slot'
        verbose_name_plural = 'Appointment Slots'

    def __str__(self):
        service_text = f" - {self.service.name}" if self.service else ""
        return f"{self.facility.name} on {self.appointment_date} ({self.start_time.strftime('%H:%M')} - {self.end_time.strftime('%H:%M')}){service_text}"

    @property
    def is_full(self):
        return self.booked_count >= self.maximum_patients

    @property
    def available_spots(self):
        return max(0, self.maximum_patients - self.booked_count)

    @property
    def is_future(self):
        today = timezone.now().date()
        return self.appointment_date >= today


class Appointment(models.Model):
    STATUS_REQUESTED = 'Requested'
    STATUS_CONFIRMED = 'Confirmed'
    STATUS_CANCELLED = 'Cancelled'
    STATUS_COMPLETED = 'Completed'

    STATUS_CHOICES = [
        (STATUS_REQUESTED, 'Requested'),
        (STATUS_CONFIRMED, 'Confirmed'),
        (STATUS_CANCELLED, 'Cancelled'),
        (STATUS_COMPLETED, 'Completed'),
    ]

    reference_number = models.CharField(
        max_length=32,
        unique=True,
        editable=False,
        default=generate_appointment_reference
    )
    citizen = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='appointments'
    )
    facility = models.ForeignKey(
        'facilities.Facility',
        on_delete=models.CASCADE,
        related_name='appointments'
    )
    service = models.ForeignKey(
        'facilities.Service',
        on_delete=models.PROTECT,
        related_name='appointments'
    )
    slot = models.ForeignKey(
        AppointmentSlot,
        on_delete=models.CASCADE,
        related_name='appointments'
    )
    token_number = models.PositiveIntegerField()
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_CONFIRMED
    )
    citizen_notes = models.TextField(blank=True, help_text='Optional remarks or symptoms for consultation')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-slot__appointment_date', '-slot__start_time', 'token_number']
        verbose_name = 'Appointment'
        verbose_name_plural = 'Appointments'

    def __str__(self):
        return f"Token #{self.token_number} [{self.reference_number}] {self.citizen.username} @ {self.facility.name} ({self.status})"

    def save(self, *args, **kwargs):
        if not self.reference_number:
            self.reference_number = generate_appointment_reference()
        if not self.token_number:
            # Generate sequential token number for this facility and date
            max_token = Appointment.objects.filter(
                facility=self.facility,
                slot__appointment_date=self.slot.appointment_date
            ).aggregate(models.Max('token_number'))['token_number__max']
            self.token_number = (max_token or 0) + 1
        super().save(*args, **kwargs)

    @property
    def status_badge_class(self):
        mapping = {
            self.STATUS_REQUESTED: 'warning text-dark',
            self.STATUS_CONFIRMED: 'success',
            self.STATUS_CANCELLED: 'danger',
            self.STATUS_COMPLETED: 'info text-dark',
        }
        return mapping.get(self.status, 'secondary')

    def can_cancel(self, user):
        """Citizens can cancel only their own future Requested or Confirmed appointments."""
        if self.citizen != user and not user.is_superuser:
            return False
        if self.status not in [self.STATUS_REQUESTED, self.STATUS_CONFIRMED]:
            return False
        return self.slot.appointment_date >= timezone.now().date()
