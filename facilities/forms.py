from django import forms
from .models import Facility, AvailabilityUpdate, AccessibilityFeature, FacilityService, Service


class FacilityForm(forms.ModelForm):
    class Meta:
        model = Facility
        fields = [
            'name', 'facility_type', 'address', 'village', 'block',
            'district', 'state', 'pincode', 'contact_number',
            'operating_hours', 'description', 'latitude', 'longitude'
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'facility_type': forms.Select(attrs={'class': 'form-select'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'village': forms.TextInput(attrs={'class': 'form-control'}),
            'block': forms.TextInput(attrs={'class': 'form-control'}),
            'district': forms.TextInput(attrs={'class': 'form-control'}),
            'state': forms.TextInput(attrs={'class': 'form-control'}),
            'pincode': forms.TextInput(attrs={'class': 'form-control'}),
            'contact_number': forms.TextInput(attrs={'class': 'form-control'}),
            'operating_hours': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'latitude': forms.NumberInput(attrs={'class': 'form-control', 'step': 'any'}),
            'longitude': forms.NumberInput(attrs={'class': 'form-control', 'step': 'any'}),
        }


class AvailabilityUpdateForm(forms.ModelForm):
    class Meta:
        model = AvailabilityUpdate
        fields = ['medicine_status', 'bed_status', 'staff_status', 'average_wait_time']
        widgets = {
            'medicine_status': forms.Select(attrs={'class': 'form-select'}),
            'bed_status': forms.Select(attrs={'class': 'form-select'}),
            'staff_status': forms.Select(attrs={'class': 'form-select'}),
            'average_wait_time': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 15-30 mins'}),
        }


class AccessibilityFeatureForm(forms.ModelForm):
    class Meta:
        model = AccessibilityFeature
        fields = ['ramp_available', 'wheelchair_accessible', 'accessible_toilet', 'parking_available', 'waiting_area', 'notes']
        widgets = {
            'ramp_available': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'wheelchair_accessible': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'accessible_toilet': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'parking_available': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'waiting_area': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Optional accessibility notes'}),
        }


class FacilityServiceForm(forms.ModelForm):
    class Meta:
        model = FacilityService
        fields = ['service', 'availability_status', 'notes']
        widgets = {
            'service': forms.Select(attrs={'class': 'form-select'}),
            'availability_status': forms.Select(attrs={'class': 'form-select'}),
            'notes': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Mon-Fri 9am-1pm'}),
        }
