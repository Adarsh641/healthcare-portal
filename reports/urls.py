from django.urls import path
from . import views

app_name = 'reports'

urlpatterns = [
    path('dashboard/', views.citizen_dashboard, name='citizen_dashboard'),
    path('submit/', views.report_submit, name='report_submit'),
    path('my-reports/', views.citizen_report_list, name='citizen_report_list'),
    path('notifications/', views.notification_list, name='notifications'),
    path('notifications/mark-all-read/', views.mark_all_notifications_read, name='mark_all_notifications_read'),
    path('notifications/<int:pk>/mark-read/', views.mark_notification_read, name='mark_notification_read'),
    path('<str:reference_number>/', views.report_detail, name='report_detail'),
]
