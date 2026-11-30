from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    path('', views.home, name='home'),
    path('faq-notices/', views.faq_notices, name='faq_notices'),
    path('about/', views.about, name='about'),
]
