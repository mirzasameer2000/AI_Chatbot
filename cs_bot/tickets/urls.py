from django.urls import path
from . import views

urlpatterns = [
    path('tickets/ingest/', views.ingest, name='ingest'),
    path('analytics/summary/', views.analytics_summary, name='analytics-summary'),
    path('health/', views.health, name='health'),
]
