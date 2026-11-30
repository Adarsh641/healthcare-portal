from django import forms
from django.utils import timezone
from .models import Appointment, AppointmentSlot
from facilities.models import Facility, Service


class CitizenAppointmentBookingForm(forms.ModelForm):
    service = forms.ModelChoiceField(
        queryset=Service.objects.none(),
        widget=forms.Select(attrs={'class': 'form-select'}),
        empty_label="-- Select Health Service --",
        required=True
    )
    slot = forms.ModelChoiceField(
        queryset=AppointmentSlot.objects.none(),
        widget=forms.Select(attrs={'class': 'form-select'}),
        empty_label="-- Select Available Date & Time Slot --",
        required=True
    )
    citizen_notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Optional brief notes regarding reason for visit or symptoms (do not enter sensitive medical history).'
        }),
        help_text='Optional remarks for the consulting healthcare staff.'
    )

    class Meta:
        model = Appointment
        fields = ['service', 'slot', 'citizen_notes']

    def __init__(self, *args, facility=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.facility = facility
        today = timezone.now().date()

        if facility:
            # Only services offered at this facility if any, else all services
            facility_services = facility.facility_services.values_list('service_id', flat=True)
            if facility_services:
                self.fields['service'].queryset = Service.objects.filter(id__in=facility_services).order_by('name')
            else:
                self.fields['service'].queryset = Service.objects.all().order_by('name')

            # Active future slots for this facility
            self.fields['slot'].queryset = AppointmentSlot.objects.filter(
                facility=facility,
                is_active=True,
                appointment_date__gte=today
            ).order_by('appointment_date', 'start_time')
            
            def format_slot_label(obj):
                status_text = " [FULLY BOOKED]" if obj.is_full else f" - {obj.available_spots} spots left"
                service_text = f" [{obj.service.name}]" if obj.service else ""
                return f"{obj.appointment_date.strftime('%d %b %Y')} ({obj.start_time.strftime('%H:%M')} - {obj.end_time.strftime('%H:%M')}){status_text}{service_text}"

            self.fields['slot'].label_from_instance = format_slot_label

    def clean_slot(self):
        slot = self.cleaned_data.get('slot')
        if not slot:
            raise forms.ValidationError("Please select an appointment slot.")
        if not slot.is_active:
            raise forms.ValidationError("This appointment slot is no longer active.")
        if slot.appointment_date < timezone.now().date():
            raise forms.ValidationError("Cannot book appointments for past dates.")
        if slot.is_full:
            raise forms.ValidationError("This appointment slot is fully booked. Please select another slot.")
        return slot


class AppointmentSlotForm(forms.ModelForm):
    appointment_date = forms.DateField(
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        initial=timezone.now().date
    )
    start_time = forms.TimeField(
        widget=forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'})
    )
    end_time = forms.TimeField(
        widget=forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'})
    )

    class Meta:
        model = AppointmentSlot
        fields = ['facility', 'service', 'appointment_date', 'start_time', 'end_time', 'maximum_patients', 'is_active']
        widgets = {
            'facility': forms.Select(attrs={'class': 'form-select'}),
            'service': forms.Select(attrs={'class': 'form-select'}),
            'maximum_patients': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user and not user.is_superuser:
            profile = getattr(user, 'profile', None)
            if profile and profile.is_facility_staff and profile.assigned_facility:
                self.fields['facility'].queryset = Facility.objects.filter(pk=profile.assigned_facility.pk)
                self.fields['facility'].initial = profile.assigned_facility
                self.fields['facility'].widget.attrs['readonly'] = 'readonly'

    def clean(self):
        cleaned_data = super().clean()
        start = cleaned_data.get('start_time')
        end = cleaned_data.get('end_time')
        if start and end and start >= end:
            self.add_error('end_time', "End time must be after start time.")
        return cleaned_data


class AppointmentStatusUpdateForm(forms.ModelForm):
    class Meta:
        model = Appointment
        fields = ['status']
        widgets = {
            'status': forms.Select(attrs={'class': 'form-select'}),
        }
