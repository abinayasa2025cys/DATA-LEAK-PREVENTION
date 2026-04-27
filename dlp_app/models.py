"""
DLP Lite – Database Models
Django saves these to db.sqlite3 automatically.

Tables created:
  - dlp_app_incident  : every scan result stored permanently
  - dlp_app_dlppolicy : the 10 DLP rules stored in database
"""

from django.db import models
from django.utils import timezone


class DLPPolicy(models.Model):
    """
    Stores each DLP detection rule in the database.
    Seeded automatically on first run via apps.py ready().
    """
    SEVERITY_CHOICES = [
        ('CRITICAL', 'Critical'),
        ('HIGH',     'High'),
        ('MEDIUM',   'Medium'),
        ('LOW',      'Low'),
    ]

    name        = models.CharField(max_length=100, unique=True)
    pattern     = models.TextField()
    severity    = models.CharField(max_length=10, choices=SEVERITY_CHOICES)
    category    = models.CharField(max_length=50)
    description = models.TextField()
    is_active   = models.BooleanField(default=True)
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['severity', 'name']
        verbose_name = 'DLP Policy'
        verbose_name_plural = 'DLP Policies'

    def __str__(self):
        return f"{self.name} [{self.severity}]"


class Incident(models.Model):
    """
    Every scan (text or file) creates one Incident row in the database.
    This is the main value of using Django — incidents are saved permanently.
    """
    ACTION_CHOICES = [
        ('BLOCKED', 'Blocked'),
        ('ALLOWED', 'Allowed'),
    ]
    RISK_CHOICES = [
        ('CRITICAL', 'Critical'),
        ('HIGH',     'High'),
        ('MEDIUM',   'Medium'),
        ('LOW',      'Low'),
        ('SAFE',     'Safe'),
    ]

    timestamp      = models.DateTimeField(default=timezone.now)
    source         = models.CharField(max_length=255)   # "Text Input" or "File: filename.csv"
    risk_level     = models.CharField(max_length=10, choices=RISK_CHOICES)
    action         = models.CharField(max_length=10, choices=ACTION_CHOICES)
    findings_count = models.IntegerField(default=0)
    text_preview   = models.TextField(blank=True)        # first 100 chars of input
    findings_json  = models.TextField(default='[]')      # full findings stored as JSON string

    class Meta:
        ordering = ['-timestamp']   # newest first
        verbose_name = 'Incident'
        verbose_name_plural = 'Incidents'

    def __str__(self):
        return f"#{self.id} {self.source} – {self.risk_level} [{self.action}]"

    def get_timestamp_str(self):
        """Return timestamp as formatted string for API response."""
        return self.timestamp.strftime('%Y-%m-%d %H:%M:%S')
