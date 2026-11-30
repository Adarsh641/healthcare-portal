from django.urls import path
from . import views

app_name = 'appointments'

urlpatterns = [
    # Citizen endpoints
    path('book/<int:facility_id>/', views.book_appointment, name='book_appointment'),
    path('my-appointments/', views.my_appointments, name='my_appointments'),
    path('<str:reference_number>/', views.appointment_detail, name='appointment_detail'),
    path('<str:reference_number>/cancel/', views.cancel_appointment, name='cancel_appointment'),

    # Staff and Admin management endpoints
    path('manage/list/', views.facility_appointments_manage, name='facility_appointments_manage'),
    path('manage/slots/', views.slots_manage, name='slots_manage'),
    path('manage/slots/add/', views.slot_create, name='slot_create'),
    path('manage/slots/<int:pk>/edit/', views.slot_edit, name='slot_edit'),
    path('manage/slots/<int:pk>/toggle/', views.slot_toggle, name='slot_toggle'),
]
