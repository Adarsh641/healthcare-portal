from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from .models import Facility, FacilityService, AccessibilityFeature, AvailabilityUpdate, Service
from .forms import FacilityForm, AvailabilityUpdateForm, AccessibilityFeatureForm, FacilityServiceForm
from accounts.permissions import can_edit_facility


def facility_list(request):
    query = request.GET.get('q', '').strip()
    facility_type = request.GET.get('type', '').strip()
    district = request.GET.get('district', '').strip()

    facilities = Facility.objects.all().prefetch_related('facility_services__service')

    if query:
        facilities = facilities.filter(
            Q(name__icontains=query) |
            Q(village__icontains=query) |
            Q(block__icontains=query) |
            Q(district__icontains=query) |
            Q(pincode__icontains=query)
        )

    if facility_type:
        facilities = facilities.filter(facility_type=facility_type)

    if district:
        facilities = facilities.filter(district__iexact=district)

    paginator = Paginator(facilities, 9)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    all_districts = Facility.objects.values_list('district', flat=True).distinct().order_by('district')
    facility_types = Facility.FACILITY_TYPE_CHOICES

    context = {
        'facilities': page_obj,
        'page_obj': page_obj,
        'query': query,
        'selected_type': facility_type,
        'selected_district': district,
        'districts': all_districts,
        'facility_types': facility_types,
        'total_count': facilities.count(),
    }
    return render(request, 'facilities/facility_list.html', context)


def facility_detail(request, pk):
    facility = get_object_or_404(
        Facility.objects.prefetch_related('facility_services__service', 'availability_updates'),
        pk=pk
    )
    accessibility, _ = AccessibilityFeature.objects.get_or_create(facility=facility)
    latest_update = facility.latest_availability
    services = facility.facility_services.select_related('service').all()

    # Check edit permission
    user_can_edit = can_edit_facility(request.user, facility)

    context = {
        'facility': facility,
        'accessibility': accessibility,
        'latest_update': latest_update,
        'services': services,
        'user_can_edit': user_can_edit,
    }
    return render(request, 'facilities/facility_detail.html', context)


@login_required
def facility_edit(request, pk):
    facility = get_object_or_404(Facility, pk=pk)
    if not can_edit_facility(request.user, facility):
        messages.error(request, "Permission denied: You can only edit your assigned facility.")
        return redirect('facilities:facility_detail', pk=pk)

    if request.method == 'POST':
        form = FacilityForm(request.POST, instance=facility)
        if form.is_valid():
            form.save()
            messages.success(request, f"Facility details for '{facility.name}' updated successfully.")
            return redirect('facilities:facility_detail', pk=pk)
        else:
            messages.error(request, "Please check the errors below.")
    else:
        form = FacilityForm(instance=facility)

    return render(request, 'facilities/facility_form.html', {
        'facility': facility,
        'form': form,
        'title': f"Edit Facility: {facility.name}"
    })


@login_required
def facility_availability_update(request, pk):
    facility = get_object_or_404(Facility, pk=pk)
    if not can_edit_facility(request.user, facility):
        messages.error(request, "Permission denied: You cannot update availability for this facility.")
        return redirect('facilities:facility_detail', pk=pk)

    if request.method == 'POST':
        form = AvailabilityUpdateForm(request.POST)
        if form.is_valid():
            update = form.save(commit=False)
            update.facility = facility
            update.updated_by = request.user
            update.save()
            messages.success(request, f"Live availability status for '{facility.name}' updated successfully.")
            return redirect('facilities:facility_detail', pk=pk)
        else:
            messages.error(request, "Please correct the form errors.")
    else:
        latest = facility.latest_availability
        initial_data = {}
        if latest:
            initial_data = {
                'medicine_status': latest.medicine_status,
                'bed_status': latest.bed_status,
                'staff_status': latest.staff_status,
                'average_wait_time': latest.average_wait_time,
            }
        form = AvailabilityUpdateForm(initial=initial_data)

    return render(request, 'facilities/availability_update_form.html', {
        'facility': facility,
        'form': form,
    })


@login_required
def facility_accessibility_update(request, pk):
    facility = get_object_or_404(Facility, pk=pk)
    if not can_edit_facility(request.user, facility):
        messages.error(request, "Permission denied: You cannot update accessibility features for this facility.")
        return redirect('facilities:facility_detail', pk=pk)

    accessibility, _ = AccessibilityFeature.objects.get_or_create(facility=facility)

    if request.method == 'POST':
        form = AccessibilityFeatureForm(request.POST, instance=accessibility)
        if form.is_valid():
            form.save()
            messages.success(request, f"Accessibility features updated for '{facility.name}'.")
            return redirect('facilities:facility_detail', pk=pk)
        else:
            messages.error(request, "Please correct the form errors.")
    else:
        form = AccessibilityFeatureForm(instance=accessibility)

    return render(request, 'facilities/accessibility_form.html', {
        'facility': facility,
        'form': form,
    })
