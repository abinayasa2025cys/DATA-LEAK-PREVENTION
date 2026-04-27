"""
DLP Lite – App URL Patterns
"""

from django.urls import path
from . import views

urlpatterns = [
    # ── Main page ──────────────────────────────────────────────────────────
    path('', views.index, name='index'),

    # ── API endpoints ──────────────────────────────────────────────────────
    path('api/status/',           views.api_status,           name='api-status'),
    path('api/scan/text/',        views.api_scan_text,        name='api-scan-text'),
    path('api/scan/file/',        views.api_scan_file,        name='api-scan-file'),
    path('api/incidents/',        views.api_incidents,        name='api-incidents'),
    path('api/incidents/clear/',  views.api_incidents_clear,  name='api-incidents-clear'),
    path('api/policies/',         views.api_policies,         name='api-policies'),
    path('api/stats/',            views.api_stats,            name='api-stats'),
]
