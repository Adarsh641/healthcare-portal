from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from .models import Appointment, AppointmentSlot
from .forms import CitizenAppointmentBookingForm, AppointmentSlotForm, AppointmentStatusUpdateForm
from facilities.models import Facility, Service
from reports.models import Notification
from accounts.models import UserProfile
from accounts.permissions import staff_required, can_edit_facility


@login_required
def book_appointment(request, facility_id):
    facility = get_object_or_404(Facility, pk=facility_id)

    if request.method == 'POST':
        form = CitizenAppointmentBookingForm(request.POST, facility=facility)
        if form.is_valid():
            slot_id = form.cleaned_data['slot'].id
            with transaction.atomic():
                # Lock the slot to avoid concurrent overbooking
                slot = AppointmentSlot.objects.select_for_update().get(id=slot_id)
                if slot.is_full:
                    messages.error(request, "Sorry, this appointment slot just became fully booked. Please select another slot.")
                    return render(request, 'appointments/appointment_book.html', {'facility': facility, 'form': form})

                appointment = form.save(commit=False)
                appointment.citizen = request.user
                appointment.facility = facility
                appointment.slot = slot
                appointment.status = Appointment.STATUS_CONFIRMED
                appointment.save()

                # Increment booked count on slot
                slot.booked_count += 1
                slot.save()

                # Create notification for citizen
                Notification.objects.create(
                    user=request.user,
                    title=f"Appointment Confirmed (Token #{appointment.token_number})",
                    message=(
                        f"Your appointment at {facility.name} for {appointment.service.name} "
                        f"on {slot.appointment_date.strftime('%d %b %Y')} ({slot.start_time.strftime('%H:%M')} - {slot.end_time.strftime('%H:%M')}) "
                        f"is confirmed. Token Number: #{appointment.token_number}."
                    ),
                    notification_type=Notification.TYPE_APPOINTMENT,
                    related_appointment=appointment
                )

                # Notify authorized facility staff
                for staff in facility.staff_members.all():
                    Notification.objects.create(
                        user=staff.user,
                        title=f"New Appointment: Token #{appointment.token_number}",
                        message=f"New appointment booked for {appointment.service.name} on {slot.appointment_date.strftime('%d %b %Y')} (Token #{appointment.token_number}).",
                        notification_type=Notification.TYPE_APPOINTMENT,
                        related_appointment=appointment
                    )

            messages.success(
                request,
                f"Appointment booked successfully! Your Token Number is #{appointment.token_number} (Ref: {appointment.reference_number})."
            )
            return redirect('appointments:appointment_detail', reference_number=appointment.reference_number)
        else:
            messages.error(request, "Could not book appointment. Please review the errors below.")
    else:
        form = CitizenAppointmentBookingForm(facility=facility)

    return render(request, 'appointments/appointment_book.html', {
        'facility': facility,
        'form': form,
    })


@login_required
def my_appointments(request):
    status_filter = request.GET.get('status', '').strip()
    appointments = Appointment.objects.filter(citizen=request.user).select_related('facility', 'service', 'slot')

    if status_filter:
        appointments = appointments.filter(status=status_filter)

    paginator = Paginator(appointments, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    context = {
        'appointments': page_obj,
        'page_obj': page_obj,
        'selected_status': status_filter,
        'statuses': Appointment.STATUS_CHOICES,
        'total_count': appointments.count(),
    }
    return render(request, 'appointments/my_appointments.html', context)


@login_required
def appointment_detail(request, reference_number):
    appointment = get_object_or_404(
        Appointment.objects.select_related('facility', 'service', 'slot', 'citizen'),
        reference_number=reference_number
    )

    user = request.user
    profile = getattr(user, 'profile', None)
    is_citizen = (appointment.citizen == user)
    is_staff_for_facility = (
        profile and profile.is_facility_staff and profile.assigned_facility_id == appointment.facility_id
    )
    is_admin = user.is_superuser or (profile and profile.is_admin_or_higher)

    if not (is_citizen or is_staff_for_facility or is_admin):
        messages.error(request, "Permission denied: You cannot view this appointment.")
        return redirect('accounts:dashboard_redirect')

    status_form = None
    if is_staff_for_facility or is_admin:
        if request.method == 'POST':
            status_form = AppointmentStatusUpdateForm(request.POST, instance=appointment)
            if status_form.is_valid():
                old_status = appointment.status
                new_status = status_form.cleaned_data['status']
                with transaction.atomic():
                    updated_apt = status_form.save()
                    # If cancelled, release slot capacity
                    if new_status == Appointment.STATUS_CANCELLED and old_status != Appointment.STATUS_CANCELLED:
                        slot = updated_apt.slot
                        if slot.booked_count > 0:
                            slot.booked_count -= 1
                            slot.save()

                    # Notify citizen
                    Notification.objects.create(
                        user=updated_apt.citizen,
                        title=f"Appointment Status Update: #{updated_apt.reference_number}",
                        message=f"Your appointment at {updated_apt.facility.name} (Token #{updated_apt.token_number}) is now '{new_status}'.",
                        notification_type=Notification.TYPE_APPOINTMENT,
                        related_appointment=updated_apt
                    )

                messages.success(request, f"Appointment status updated to '{new_status}'.")
                return redirect('appointments:appointment_detail', reference_number=appointment.reference_number)
        else:
            status_form = AppointmentStatusUpdateForm(instance=appointment)

    context = {
        'appointment': appointment,
        'status_form': status_form,
        'can_cancel': appointment.can_cancel(user),
        'is_staff_or_admin': (is_staff_for_facility or is_admin),
    }
    return render(request, 'appointments/appointment_detail.html', context)


@login_required
def cancel_appointment(request, reference_number):
    if request.method != 'POST':
        return redirect('appointments:appointment_detail', reference_number=reference_number)

    appointment = get_object_or_404(Appointment, reference_number=reference_number)

    if not appointment.can_cancel(request.user):
        messages.error(request, "You cannot cancel this appointment.")
        return redirect('appointments:appointment_detail', reference_number=reference_number)

    with transaction.atomic():
        appointment.status = Appointment.STATUS_CANCELLED
        appointment.save()

        slot = appointment.slot
        if slot.booked_count > 0:
            slot.booked_count -= 1
            slot.save()

        Notification.objects.create(
            user=appointment.citizen,
            title=f"Appointment Cancelled: #{appointment.reference_number}",
            message=f"Your appointment at {appointment.facility.name} (Token #{appointment.token_number}) has been cancelled.",
            notification_type=Notification.TYPE_APPOINTMENT,
            related_appointment=appointment
        )

        for staff in appointment.facility.staff_members.all():
            Notification.objects.create(
                user=staff.user,
                title=f"Appointment Cancelled: Token #{appointment.token_number}",
                message=f"Appointment #{appointment.reference_number} for {appointment.service.name} at {appointment.facility.name} was cancelled.",
                notification_type=Notification.TYPE_APPOINTMENT,
                related_appointment=appointment
            )

    messages.success(request, f"Appointment {appointment.reference_number} has been cancelled successfully.")
    return redirect('appointments:my_appointments')


# Staff and Administrator Views
@login_required
@staff_required
def facility_appointments_manage(request):
    user = request.user
    profile = getattr(user, 'profile', None)
    is_admin = user.is_superuser or (profile and profile.is_admin_or_higher)

    if is_admin:
        facility_id = request.GET.get('facility')
        if facility_id:
            appointments = Appointment.objects.filter(facility_id=facility_id)
            current_facility = Facility.objects.filter(pk=facility_id).first()
        else:
            appointments = Appointment.objects.all()
            current_facility = None
        facilities = Facility.objects.all()
    else:
        current_facility = getattr(profile, 'assigned_facility', None)
        if not current_facility:
            messages.warning(request, "You have not been assigned to a healthcare facility yet.")
            return redirect('dashboard:staff_dashboard')
        appointments = Appointment.objects.filter(facility=current_facility)
        facilities = None

    appointments = appointments.select_related('facility', 'service', 'slot', 'citizen')

    # Date filter
    date_filter = request.GET.get('date', '').strip()
    status_filter = request.GET.get('status', '').strip()
    q = request.GET.get('q', '').strip()

    if date_filter:
        appointments = appointments.filter(slot__appointment_date=date_filter)
    if status_filter:
        appointments = appointments.filter(status=status_filter)
    if q:
        appointments = appointments.filter(
            Q(reference_number__icontains=q) |
            Q(citizen__username__icontains=q) |
            Q(citizen__profile__full_name__icontains=q) |
            Q(token_number__icontains=q)
        )

    paginator = Paginator(appointments, 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    context = {
        'appointments': page_obj,
        'page_obj': page_obj,
        'current_facility': current_facility,
        'facilities': facilities,
        'is_admin': is_admin,
        'date_filter': date_filter,
        'status_filter': status_filter,
        'statuses': Appointment.STATUS_CHOICES,
        'q': q,
        'total_count': appointments.count(),
    }
    return render(request, 'appointments/manage_appointments.html', context)


@login_required
@staff_required
def slots_manage(request):
    user = request.user
    profile = getattr(user, 'profile', None)
    is_admin = user.is_superuser or (profile and profile.is_admin_or_higher)

    if is_admin:
        facility_id = request.GET.get('facility')
        if facility_id:
            slots = AppointmentSlot.objects.filter(facility_id=facility_id)
            current_facility = Facility.objects.filter(pk=facility_id).first()
        else:
            slots = AppointmentSlot.objects.all()
            current_facility = None
        facilities = Facility.objects.all()
    else:
        current_facility = getattr(profile, 'assigned_facility', None)
        if not current_facility:
            messages.warning(request, "You have not been assigned to a healthcare facility yet.")
            return redirect('dashboard:staff_dashboard')
        slots = AppointmentSlot.objects.filter(facility=current_facility)
        facilities = None

    slots = slots.select_related('facility', 'service').order_by('-appointment_date', 'start_time')

    paginator = Paginator(slots, 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    context = {
        'slots': page_obj,
        'page_obj': page_obj,
        'current_facility': current_facility,
        'facilities': facilities,
        'is_admin': is_admin,
    }
    return render(request, 'appointments/manage_slots.html', context)


@login_required
@staff_required
def slot_create(request):
    user = request.user
    profile = getattr(user, 'profile', None)
    is_admin = user.is_superuser or (profile and profile.is_admin_or_higher)

    if request.method == 'POST':
        form = AppointmentSlotForm(request.POST, user=user)
        if form.is_valid():
            slot = form.save(commit=False)
            if not is_admin:
                slot.facility = profile.assigned_facility
            slot.save()
            messages.success(request, f"New appointment slot on {slot.appointment_date} created successfully.")
            return redirect('appointments:slots_manage')
        else:
            messages.error(request, "Please correct the errors in the slot form.")
    else:
        initial = {}
        if not is_admin and profile and profile.assigned_facility:
            initial['facility'] = profile.assigned_facility
        form = AppointmentSlotForm(user=user, initial=initial)

    return render(request, 'appointments/slot_form.html', {
        'form': form,
        'title': 'Create Appointment Slot'
    })


@login_required
@staff_required
def slot_edit(request, pk):
    slot = get_object_or_404(AppointmentSlot, pk=pk)
    user = request.user
    profile = getattr(user, 'profile', None)
    is_admin = user.is_superuser or (profile and profile.is_admin_or_higher)

    if not is_admin:
        if not (profile and profile.assigned_facility_id == slot.facility_id):
            messages.error(request, "Permission denied: You cannot edit slots for other facilities.")
            return redirect('appointments:slots_manage')

    if request.method == 'POST':
        old_date = slot.appointment_date
        old_start = slot.start_time
        old_end = slot.end_time
        form = AppointmentSlotForm(request.POST, instance=slot, user=user)
        if form.is_valid():
            updated_slot = form.save()

            # If date or time changed, notify citizens booked on this slot
            if (old_date != updated_slot.appointment_date or
                old_start != updated_slot.start_time or
                old_end != updated_slot.end_time):
                for apt in updated_slot.appointments.exclude(status=Appointment.STATUS_CANCELLED):
                    Notification.objects.create(
                        user=apt.citizen,
                        title=f"Appointment Rescheduled: #{apt.reference_number}",
                        message=(
                            f"Your appointment at {updated_slot.facility.name} (Token #{apt.token_number}) "
                            f"has been rescheduled to {updated_slot.appointment_date.strftime('%d %b %Y')} "
                            f"({updated_slot.start_time.strftime('%H:%M')} - {updated_slot.end_time.strftime('%H:%M')})."
                        ),
                        notification_type=Notification.TYPE_APPOINTMENT,
                        related_appointment=apt
                    )

            messages.success(request, f"Appointment slot for {slot.appointment_date} updated.")
            return redirect('appointments:slots_manage')
        else:
            messages.error(request, "Please correct the form errors.")
    else:
        form = AppointmentSlotForm(instance=slot, user=user)

    return render(request, 'appointments/slot_form.html', {
        'form': form,
        'slot': slot,
        'title': f'Edit Appointment Slot: {slot.facility.name}'
    })


@login_required
@staff_required
def slot_toggle(request, pk):
    if request.method != 'POST':
        return redirect('appointments:slots_manage')

    slot = get_object_or_404(AppointmentSlot, pk=pk)
    user = request.user
    profile = getattr(user, 'profile', None)
    is_admin = user.is_superuser or (profile and profile.is_admin_or_higher)

    if not is_admin:
        if not (profile and profile.assigned_facility_id == slot.facility_id):
            messages.error(request, "Permission denied.")
            return redirect('appointments:slots_manage')

    slot.is_active = not slot.is_active
    slot.save()
    status_str = "activated" if slot.is_active else "deactivated"
    messages.success(request, f"Slot for {slot.appointment_date} has been {status_str}.")
    return redirect('appointments:slots_manage')
