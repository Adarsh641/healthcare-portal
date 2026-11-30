from django import forms
from django.contrib.auth.models import User
from django.utils import timezone
from .models import ServiceReport, ReportUpdate, ReportCategory
from facilities.models import Facility
from accounts.models import UserProfile


class ServiceReportForm(forms.ModelForm):
    incident_date = forms.DateField(
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        initial=timezone.now().date
    )

    class Meta:
        model = ServiceReport
        fields = ['facility', 'category', 'incident_date', 'description', 'photo']
        widgets = {
            'facility': forms.Select(attrs={'class': 'form-select'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Provide clear details of the service quality issue, staff conduct, medicine shortage, waiting time, or infrastructure deficiency.'
            }),
            'photo': forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
        }
        help_texts = {
            'description': 'Please do not include sensitive personal health records, Aadhaar numbers, or medical diagnoses.',
            'photo': 'Optional photo proof (Max 5MB; JPEG, PNG, or WebP).',
        }

    def clean_incident_date(self):
        incident_date = self.cleaned_data.get('incident_date')
        if incident_date and incident_date > timezone.now().date():
            raise forms.ValidationError("Incident date cannot be in the future.")
        return incident_date


class ReportUpdateForm(forms.ModelForm):
    new_status = forms.ChoiceField(
        choices=ServiceReport.STATUS_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
        required=True
    )

    class Meta:
        model = ReportUpdate
        fields = ['new_status', 'message', 'is_visible_to_citizen']
        widgets = {
            'message': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Explain action taken, reason for status update, or follow-up instructions...'
            }),
            'is_visible_to_citizen': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
        help_texts = {
            'is_visible_to_citizen': 'If checked, the citizen will see this status and explanation in their report timeline.'
        }


class AdminReportAssignForm(forms.ModelForm):
    assigned_to = forms.ModelChoiceField(
        queryset=User.objects.filter(profile__role__in=[UserProfile.ROLE_STAFF, UserProfile.ROLE_HEALTH_ADMIN]),
        required=False,
        empty_label='-- Unassigned --',
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    status = forms.ChoiceField(
        choices=ServiceReport.STATUS_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    admin_notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Optional internal or citizen notification update'}),
        help_text='An update entry will be added with these remarks.'
    )
    is_visible_to_citizen = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )

    class Meta:
        model = ServiceReport
        fields = ['status', 'assigned_to']
