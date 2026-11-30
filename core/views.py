from django.shortcuts import render
from facilities.models import Facility
from reports.models import ServiceReport, ReportCategory


def home(request):
    total_facilities = Facility.objects.count()
    total_reports = ServiceReport.objects.count()
    resolved_reports = ServiceReport.objects.filter(status=ServiceReport.STATUS_RESOLVED).count()
    
    # Recent featured facilities
    recent_facilities = Facility.objects.all()[:4]
    categories = ReportCategory.objects.all()[:6]

    context = {
        'total_facilities': total_facilities,
        'total_reports': total_reports,
        'resolved_reports': resolved_reports,
        'recent_facilities': recent_facilities,
        'categories': categories,
    }
    return render(request, 'core/home.html', context)


def faq_notices(request):
    return render(request, 'core/faq_notices.html')


def about(request):
    return render(request, 'core/about.html')
