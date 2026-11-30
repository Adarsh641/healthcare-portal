from django.urls import path
from . import views

app_name = 'facilities'

urlpatterns = [
    path('', views.facility_list, name='facility_list'),
    path('<int:pk>/', views.facility_detail, name='facility_detail'),
    path('<int:pk>/edit/', views.facility_edit, name='facility_edit'),
    path('<int:pk>/update-availability/', views.facility_availability_update, name='facility_availability_update'),
    path('<int:pk>/update-accessibility/', views.facility_accessibility_update, name='facility_accessibility_update'),
]
