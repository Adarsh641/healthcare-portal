from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from .models import ServiceReport, ReportUpdate, ReportCategory, Notification
from .forms import ServiceReportForm, ReportUpdateForm
from facilities.models import Facility
from accounts.permissions import can_view_report


@login_required
def citizen_dashboard(request):
    user = request.user
    reports = ServiceReport.objects.filter(citizen=user)

    total_count = reports.count()
    new_count = reports.filter(status=ServiceReport.STATUS_NEW).count()
    in_progress_count = reports.filter(
        status__in=[ServiceReport.STATUS_UNDER_REVIEW, ServiceReport.STATUS_IN_PROGRESS]
    ).count()
    resolved_count = reports.filter(status=ServiceReport.STATUS_RESOLVED).count()

    recent_reports = reports[:5]
    notifications = Notification.objects.filter(user=user)[:5]

    context = {
        'total_count': total_count,
        'new_count': new_count,
        'in_progress_count': in_progress_count,
        'resolved_count': resolved_count,
        'recent_reports': recent_reports,
        'notifications': notifications,
    }
    return render(request, 'reports/citizen_dashboard.html', context)


@login_required
def report_submit(request):
    facility_id = request.GET.get('facility')
    initial_data = {}
    preselected_facility = None
    if facility_id:
        try:
            preselected_facility = Facility.objects.get(pk=facility_id)
            initial_data['facility'] = preselected_facility
        except Facility.DoesNotExist:
            pass

    if request.method == 'POST':
        form = ServiceReportForm(request.POST, request.FILES)
        if form.is_valid():
            report = form.save(commit=False)
            report.citizen = request.user
            report.save()

            # Create initial submission update
            ReportUpdate.objects.create(
                report=report,
                updated_by=request.user,
                message="Report submitted by citizen.",
                is_visible_to_citizen=True,
                old_status="",
                new_status=ServiceReport.STATUS_NEW
            )

            # Create notification for citizen
            Notification.objects.create(
                user=request.user,
                title=f"Report #{report.reference_number} Submitted",
                message=f"Your complaint regarding {report.facility.name} has been logged with reference number {report.reference_number}.",
                notification_type=Notification.TYPE_REPORT,
                related_report=report
            )

            # Notify authorized staff of the facility
            for staff in report.facility.staff_members.all():
                Notification.objects.create(
                    user=staff.user,
                    title=f"New Report Logged: {report.facility.name}",
                    message=f"A citizen logged report #{report.reference_number} ({report.category.name}).",
                    notification_type=Notification.TYPE_REPORT,
                    related_report=report
                )

            messages.success(
                request,
                f"Your report has been submitted successfully! Reference Number: {report.reference_number}"
            )
            return redirect('reports:report_detail', reference_number=report.reference_number)
        else:
            messages.error(request, "Failed to submit report. Please review the errors below.")
    else:
        form = ServiceReportForm(initial=initial_data)

    return render(request, 'reports/report_submit.html', {
        'form': form,
        'preselected_facility': preselected_facility,
    })


@login_required
def citizen_report_list(request):
    status_filter = request.GET.get('status', '').strip()
    reports = ServiceReport.objects.filter(citizen=request.user)

    if status_filter:
        reports = reports.filter(status=status_filter)

    paginator = Paginator(reports, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'reports': page_obj,
        'page_obj': page_obj,
        'selected_status': status_filter,
        'statuses': ServiceReport.STATUS_CHOICES,
        'total_count': reports.count(),
    }
    return render(request, 'reports/citizen_report_list.html', context)


@login_required
def report_detail(request, reference_number):
    report = get_object_or_404(
        ServiceReport.objects.select_related('facility', 'category', 'citizen', 'assigned_to'),
        reference_number=reference_number
    )

    if not can_view_report(request.user, report):
        messages.error(request, "Permission denied: You do not have permission to view this report.")
        return redirect('accounts:dashboard_redirect')

    # Citizens only see public updates; Staff & Admins see all updates
    user_is_staff_or_admin = (
        request.user.is_superuser or
        (hasattr(request.user, 'profile') and request.user.profile.is_admin_or_higher) or
        (hasattr(request.user, 'profile') and request.user.profile.is_facility_staff and request.user.profile.assigned_facility_id == report.facility_id)
    )

    if user_is_staff_or_admin:
        updates = report.updates.all().select_related('updated_by')
    else:
        updates = report.updates.filter(is_visible_to_citizen=True).select_related('updated_by')

    update_form = None
    if user_is_staff_or_admin:
        if request.method == 'POST':
            update_form = ReportUpdateForm(request.POST)
            if update_form.is_valid():
                new_status = update_form.cleaned_data['new_status']
                old_status = report.status
                message_text = update_form.cleaned_data['message']
                is_visible = update_form.cleaned_data['is_visible_to_citizen']

                # Create update
                ReportUpdate.objects.create(
                    report=report,
                    updated_by=request.user,
                    message=message_text,
                    is_visible_to_citizen=is_visible,
                    old_status=old_status,
                    new_status=new_status
                )

                # Update report status
                if new_status != old_status:
                    report.status = new_status
                    report.save()

                # Notify citizen if update is visible or status changed (single notification, no duplicates)
                # Citizens must not receive internal staff notes
                if is_visible or new_status != old_status:
                    update_body = f"Status: {new_status}."
                    if is_visible and message_text:
                        update_body += f" Note: {message_text[:120]}"
                    Notification.objects.create(
                        user=report.citizen,
                        title=f"Update on Report #{report.reference_number}",
                        message=update_body,
                        notification_type=Notification.TYPE_REPORT,
                        related_report=report
                    )

                messages.success(request, "Update recorded successfully.")
                return redirect('reports:report_detail', reference_number=report.reference_number)
            else:
                messages.error(request, "Error adding update.")
        else:
            update_form = ReportUpdateForm(initial={'new_status': report.status})

    context = {
        'report': report,
        'updates': updates,
        'update_form': update_form,
        'user_is_staff_or_admin': user_is_staff_or_admin,
    }
    return render(request, 'reports/report_detail.html', context)


@login_required
def notification_list(request):
    type_filter = request.GET.get('type', '').strip()
    status_filter = request.GET.get('status', '').strip()

    notifications = Notification.objects.filter(user=request.user).select_related('related_report', 'related_appointment')

    if type_filter:
        notifications = notifications.filter(notification_type=type_filter)
    if status_filter == 'unread':
        notifications = notifications.filter(is_read=False)
    elif status_filter == 'read':
        notifications = notifications.filter(is_read=True)

    unread_count = Notification.objects.filter(user=request.user, is_read=False).count()

    paginator = Paginator(notifications, 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'reports/notification_list.html', {
        'notifications': page_obj,
        'page_obj': page_obj,
        'unread_count': unread_count,
        'total_count': notifications.count(),
        'selected_type': type_filter,
        'selected_status': status_filter,
        'notification_types': Notification.TYPE_CHOICES,
    })


@login_required
def mark_notification_read(request, pk):
    notification = get_object_or_404(Notification, pk=pk, user=request.user)
    if not notification.is_read:
        notification.is_read = True
        notification.save()
        messages.success(request, f"Marked '{notification.title}' as read.")

    redirect_target = request.GET.get('redirect')
    if redirect_target == '1':
        target_url = notification.get_target_url()
        if target_url:
            return redirect(target_url)

    return redirect('reports:notifications')


@login_required
def mark_all_notifications_read(request):
    updated_count = Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    if updated_count > 0:
        messages.success(request, f"All {updated_count} notifications marked as read.")
    else:
        messages.info(request, "No unread notifications to mark.")
    return redirect('reports:notifications')
