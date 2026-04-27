"""
DLP Lite – App Configuration
Seeds the 10 DLP policy rules into the database on first run.
"""

from django.apps import AppConfig


class DlpAppConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'dlp_app'

    def ready(self):
        """Called once Django starts. Seeds DLP rules if table is empty."""
        try:
            self._seed_policies()
        except Exception:
            pass  # Table may not exist yet during first migrate

    def _seed_policies(self):
        from .models import DLPPolicy

        if DLPPolicy.objects.exists():
            return  # Already seeded

        rules = [
            {
                'name': 'Password / Secret Key',
                'pattern': r'(?i)(password|passwd|secret|api[_\-]?key|token)\s*[:=]\s*\S+',
                'severity': 'CRITICAL',
                'category': 'Credentials',
                'description': 'Detected a hardcoded password or secret key',
            },
            {
                'name': 'Social Security Number (SSN)',
                'pattern': r'\b\d{3}-\d{2}-\d{4}\b',
                'severity': 'CRITICAL',
                'category': 'Government ID',
                'description': 'Detected a US Social Security Number',
            },
            {
                'name': 'Credit Card Number',
                'pattern': r'\b(?:\d{4}[-\s]?){3}\d{4}\b',
                'severity': 'HIGH',
                'category': 'Financial',
                'description': 'Detected a credit card number pattern',
            },
            {
                'name': 'Aadhaar Number (India)',
                'pattern': r'\b\d{4}[-\s]?\d{4}[-\s]?\d{4}\b',
                'severity': 'HIGH',
                'category': 'Government ID',
                'description': 'Detected an Aadhaar card number',
            },
            {
                'name': 'PAN Card (India)',
                'pattern': r'\b[A-Z]{5}[0-9]{4}[A-Z]\b',
                'severity': 'HIGH',
                'category': 'Government ID',
                'description': 'Detected a PAN card number',
            },
            {
                'name': 'Bank Account Number',
                'pattern': r'\b\d{9,18}\b',
                'severity': 'HIGH',
                'category': 'Financial',
                'description': 'Detected a potential bank account number',
            },
            {
                'name': 'Email Address',
                'pattern': r'\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Z|a-z]{2,}\b',
                'severity': 'MEDIUM',
                'category': 'Personal Info',
                'description': 'Detected an email address',
            },
            {
                'name': 'Phone Number (India)',
                'pattern': r'\b(?:\+91[-\s]?)?[6-9]\d{9}\b',
                'severity': 'MEDIUM',
                'category': 'Personal Info',
                'description': 'Detected an Indian phone number',
            },
            {
                'name': 'IP Address',
                'pattern': r'\b(?:\d{1,3}\.){3}\d{1,3}\b',
                'severity': 'LOW',
                'category': 'Network',
                'description': 'Detected an IP address',
            },
            {
                'name': 'URL / Domain',
                'pattern': r'https?://[^\s]+',
                'severity': 'LOW',
                'category': 'Network',
                'description': 'Detected a URL',
            },
        ]

        for rule in rules:
            DLPPolicy.objects.get_or_create(name=rule['name'], defaults=rule)

        print(f"[DLP Lite] Seeded {len(rules)} DLP policy rules into database.")
