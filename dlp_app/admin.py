"""
DLP Lite – Django Admin
Register models so tutor/teacher can see everything at /admin/
"""

from django.contrib import admin
from .models import DLPPolicy, Incident


@admin.register(DLPPolicy)
class DLPPolicyAdmin(admin.ModelAdmin):
    list_display  = ('name', 'severity', 'category', 'is_active', 'created_at')
    list_filter   = ('severity', 'category', 'is_active')
    search_fields = ('name', 'description')
    ordering      = ('severity', 'name')


@admin.register(Incident)
class IncidentAdmin(admin.ModelAdmin):
    list_display  = ('id', 'timestamp', 'source', 'risk_level', 'action', 'findings_count')
    list_filter   = ('risk_level', 'action')
    search_fields = ('source', 'text_preview')
    readonly_fields = ('timestamp', 'findings_json')
    ordering      = ('-timestamp',)
