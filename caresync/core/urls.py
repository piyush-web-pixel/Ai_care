from django.urls import path
from . import views

urlpatterns = [
    path('', views.home),
    path("doctor/login/", views.doctor_login),
    path('doctor/register/', views.doctor_register),
    path("doctor/dashboard/", views.doctor_dashboard),
    path("doctor/patient/", views.create_or_get_patient),
    path("doctor/add-treatment/<str:patient_id>/", views.add_treatment),
    path("doctor/add-medicine/<int:treatment_id>/", views.add_medicine),

    path("patient/login/", views.patient_login),
    path("patient/dashboard/", views.patient_dashboard),
    path("patient/analytics/", views.patient_analytics),
    path("patient/change-password/", views.change_password),
    path('patient/update-status/', views.update_medicine_status),
    path('ai-assistant/', views.ai_assistant),
]