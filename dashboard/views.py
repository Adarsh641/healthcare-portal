import json
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.utils import timezone
from accounts.models import UserProfile
from accounts.permissions import staff_required, health_admin_required
from facilities.models import Facility, AccessibilityFeature
from facilities.forms import FacilityForm
from reports.models import ServiceReport, ReportCategory, ReportUpdate, Notification
from reports.forms import AdminReportAssignForm, ReportUpdateForm


@login_required
@staff_required
def staff_dashboard(request):
    profile = getattr(request.user, 'profile', None)
    facility = getattr(profile, 'assigned_facility', None)

    reports = ServiceReport.objects.none()
    open_reports_count = 0
    resolved_reports_count = 0
    recent_reports = []

    if facility:
        facility_reports = ServiceReport.objects.filter(facility=facility)
        open_reports_count = facility_reports.filter(
            status__in=[ServiceReport.STATUS_NEW, ServiceReport.STATUS_UNDER_REVIEW, ServiceReport.STATUS_IN_PROGRESS]
        ).count()
        resolved_reports_count = facility_reports.filter(status=ServiceReport.STATUS_RESOLVED).count()
        recent_reports = facility_reports[:8]
    elif request.user.is_superuser or (profile and profile.is_admin_or_higher):
        # Admin looking at staff view
        recent_reports = ServiceReport.objects.all()[:8]

    context = {
        'facility': facility,
        'open_reports_count': open_reports_count,
        'resolved_reports_count': resolved_reports_count,
        'recent_reports': recent_reports,
    }
    return render(request, 'dashboard/staff_dashboard.html', context)


@login_required
@health_admin_required
def admin_dashboard(request):
    total_facilities = Facility.objects.count()
    total_reports = ServiceReport.objects.count()

    open_reports = ServiceReport.objects.filter(
        status__in=[ServiceReport.STATUS_NEW, ServiceReport.STATUS_UNDER_REVIEW, ServiceReport.STATUS_IN_PROGRESS]
    ).count()
    resolved_reports = ServiceReport.objects.filter(status=ServiceReport.STATUS_RESOLVED).count()
    rejected_reports = ServiceReport.objects.filter(status=ServiceReport.STATUS_REJECTED).count()

    # Category breakdown for Chart.js
    category_counts = (
        ReportCategory.objects.annotate(report_count=Count('reports'))
        .values('name', 'report_count')
        .order_by('-report_count')
    )
    category_labels = [c['name'] for c in category_counts]
    category_data = [c['report_count'] for c in category_counts]

    # Status breakdown for Chart.js
    status_counts = (
        ServiceReport.objects.values('status')
        .annotate(total=Count('id'))
        .order_by('status')
    )
    status_dict = {item['status']: item['total'] for item in status_counts}
    all_statuses = [choice[0] for choice in ServiceReport.STATUS_CHOICES]
    status_labels = all_statuses
    status_data = [status_dict.get(s, 0) for s in all_statuses]

    # District facilities breakdown
    district_counts = (
        Facility.objects.values('district')
        .annotate(total=Count('id'))
        .order_by('-total')[:6]
    )

    # Recent unassigned or new reports
    pending_reports = ServiceReport.objects.filter(
        status__in=[ServiceReport.STATUS_NEW, ServiceReport.STATUS_UNDER_REVIEW]
    ).select_related('facility', 'category', 'citizen')[:6]

    context = {
        'total_facilities': total_facilities,
        'total_reports': total_reports,
        'open_reports': open_reports,
        'resolved_reports': resolved_reports,
        'rejected_reports': rejected_reports,
        'category_labels_json': json.dumps(category_labels),
        'category_data_json': json.dumps(category_data),
        'status_labels_json': json.dumps(status_labels),
        'status_data_json': json.dumps(status_data),
        'district_counts': district_counts,
        'pending_reports': pending_reports,
    }
    return render(request, 'dashboard/admin_dashboard.html', context)


@login_required
@health_admin_required
def admin_facilities_list(request):
    facilities = Facility.objects.all().prefetch_related('staff_members')
    facility_type = request.GET.get('type', '')
    district = request.GET.get('district', '')
    q = request.GET.get('q', '').strip()

    if q:
        facilities = facilities.filter(Q(name__icontains=q) | Q(district__icontains=q) | Q(block__icontains=q))
    if facility_type:
        facilities = facilities.filter(facility_type=facility_type)
    if district:
        facilities = facilities.filter(district__iexact=district)

    paginator = Paginator(facilities, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    all_districts = Facility.objects.values_list('district', flat=True).distinct().order_by('district')

    context = {
        'facilities': page_obj,
        'page_obj': page_obj,
        'districts': all_districts,
        'facility_types': Facility.FACILITY_TYPE_CHOICES,
        'selected_type': facility_type,
        'selected_district': district,
        'q': q,
    }
    return render(request, 'dashboard/admin_facilities_list.html', context)


@login_required
@health_admin_required
def admin_facility_create(request):
    if request.method == 'POST':
        form = FacilityForm(request.POST)
        if form.is_valid():
            facility = form.save()
            # Ensure AccessibilityFeature row exists
            AccessibilityFeature.objects.get_or_create(facility=facility)
            messages.success(request, f"New facility '{facility.name}' created successfully.")
            return redirect('dashboard:admin_facilities_list')
        else:
            messages.error(request, "Please fix the errors in the form.")
    else:
        form = FacilityForm()

    return render(request, 'facilities/facility_form.html', {
        'form': form,
        'title': 'Add New Healthcare Facility'
    })


@login_required
@health_admin_required
def admin_reports_list(request):
    reports = ServiceReport.objects.all().select_related('facility', 'category', 'citizen', 'assigned_to')

    status_filter = request.GET.get('status', '').strip()
    category_id = request.GET.get('category', '').strip()
    facility_id = request.GET.get('facility', '').strip()
    district = request.GET.get('district', '').strip()
    date_from = request.GET.get('date_from', '').strip()
    date_to = request.GET.get('date_to', '').strip()
    q = request.GET.get('q', '').strip()

    if status_filter:
        reports = reports.filter(status=status_filter)
    if category_id:
        reports = reports.filter(category_id=category_id)
    if facility_id:
        reports = reports.filter(facility_id=facility_id)
    if district:
        reports = reports.filter(facility__district__iexact=district)
    if date_from:
        reports = reports.filter(created_at__date__gte=date_from)
    if date_to:
        reports = reports.filter(created_at__date__lte=date_to)
    if q:
        reports = reports.filter(
            Q(reference_number__icontains=q) |
            Q(citizen__username__icontains=q) |
            Q(citizen__profile__full_name__icontains=q) |
            Q(description__icontains=q)
        )

    paginator = Paginator(reports, 12)
    page_obj = paginator.get_page(request.GET.get('page'))

    categories = ReportCategory.objects.all()
    facilities = Facility.objects.all()
    districts = Facility.objects.values_list('district', flat=True).distinct().order_by('district')

    context = {
        'reports': page_obj,
        'page_obj': page_obj,
        'categories': categories,
        'facilities': facilities,
        'districts': districts,
        'statuses': ServiceReport.STATUS_CHOICES,
        'status_filter': status_filter,
        'selected_category': category_id,
        'selected_facility': facility_id,
        'selected_district': district,
        'date_from': date_from,
        'date_to': date_to,
        'q': q,
        'total_count': reports.count(),
    }
    return render(request, 'dashboard/admin_reports_list.html', context)


@login_required
@health_admin_required
def admin_report_manage(request, pk):
    report = get_object_or_404(
        ServiceReport.objects.select_related('facility', 'category', 'citizen', 'assigned_to'),
        pk=pk
    )

    if request.method == 'POST':
        form = AdminReportAssignForm(request.POST, instance=report)
        if form.is_valid():
            old_status = report.status
            new_status = form.cleaned_data['status']
            assigned_to = form.cleaned_data['assigned_to']
            admin_notes = form.cleaned_data.get('admin_notes', '').strip()
            is_visible = form.cleaned_data.get('is_visible_to_citizen', True)

            report.status = new_status
            report.assigned_to = assigned_to
            report.save()

            if admin_notes:
                ReportUpdate.objects.create(
                    report=report,
                    updated_by=request.user,
                    message=admin_notes,
                    is_visible_to_citizen=is_visible,
                    old_status=old_status,
                    new_status=new_status
                )

            # Notify assigned staff if newly assigned
            if assigned_to:
                Notification.objects.create(
                    user=assigned_to,
                    title=f"Report Assigned: #{report.reference_number}",
                    message=f"You have been assigned to handle report #{report.reference_number} regarding {report.facility.name}.",
                    notification_type=Notification.TYPE_REPORT,
                    related_report=report
                )

            # Notify citizen
            if is_visible and (old_status != new_status or admin_notes):
                Notification.objects.create(
                    user=report.citizen,
                    title=f"Report Status Updated: #{report.reference_number}",
                    message=f"Your report status is now '{new_status}'." + (f" Note: {admin_notes[:120]}" if admin_notes else ""),
                    notification_type=Notification.TYPE_REPORT,
                    related_report=report
                )

            messages.success(request, f"Report {report.reference_number} has been updated successfully.")
            return redirect('reports:report_detail', reference_number=report.reference_number)
        else:
            messages.error(request, "Failed to update report. Please check errors.")
    else:
        form = AdminReportAssignForm(instance=report)

    return render(request, 'dashboard/admin_report_manage.html', {
        'report': report,
        'form': form,
    })
