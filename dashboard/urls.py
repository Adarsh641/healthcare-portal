from django.urls import path
from . import views

app_name = 'dashboard'

urlpatterns = [
    path('staff/', views.staff_dashboard, name='staff_dashboard'),
    path('admin/', views.admin_dashboard, name='admin_dashboard'),
    path('admin/facilities/', views.admin_facilities_list, name='admin_facilities_list'),
    path('admin/facilities/add/', views.admin_facility_create, name='admin_facility_create'),
    path('admin/reports/', views.admin_reports_list, name='admin_reports_list'),
    path('admin/reports/<int:pk>/manage/', views.admin_report_manage, name='admin_report_manage'),
]
