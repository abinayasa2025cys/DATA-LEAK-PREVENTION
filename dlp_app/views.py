"""
DLP Lite – Django Views
All API endpoints + the main HTML page view.

Endpoints:
  GET  /                    → Serves the main HTML page
  GET  /api/status/         → Backend health check
  POST /api/scan/text/      → Scan text for sensitive data
  POST /api/scan/file/      → Scan uploaded file
  GET  /api/incidents/      → Get all incidents from DB
  DELETE /api/incidents/clear/ → Delete all incidents from DB
  GET  /api/policies/       → Get all DLP rules from DB
  GET  /api/stats/          → Dashboard statistics
"""

import re
import json

from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.utils import timezone

from .models import DLPPolicy, Incident


# ─────────────────────────────────────────────
# MAIN PAGE VIEW
# ─────────────────────────────────────────────

def index(request):
    """Serve the main single-page application."""
    return render(request, 'dlp_app/index.html')


# ─────────────────────────────────────────────
# HELPER: DLP SCAN ENGINE
# ─────────────────────────────────────────────

def mask_value(value):
    """Mask sensitive value — show only first 2 and last 2 chars."""
    if isinstance(value, tuple):
        value = ' '.join(value).strip()
    s = str(value).strip()
    if len(s) <= 4:
        return '****'
    return s[:2] + '*' * (len(s) - 4) + s[-2:]


def scan_content(text):
    """
    Run all active DLP policy rules against the text.
    Fetches rules from the database each time (live policy updates).
    Returns a list of finding dicts.
    """
    findings = []
    policies = DLPPolicy.objects.filter(is_active=True)

    for policy in policies:
        try:
            matches = re.findall(policy.pattern, text)
        except re.error:
            continue

        if matches:
            masked = [mask_value(m) for m in matches]
            findings.append({
                'rule':        policy.name,
                'severity':    policy.severity,
                'category':    policy.category,
                'description': policy.description,
                'count':       len(matches),
                'samples':     masked[:3],
            })

    return findings


def get_risk_level(findings):
    """Calculate overall risk level from findings list."""
    if not findings:
        return 'SAFE'
    severities = [f['severity'] for f in findings]
    if 'CRITICAL' in severities:
        return 'CRITICAL'
    if 'HIGH' in severities:
        return 'HIGH'
    if 'MEDIUM' in severities:
        return 'MEDIUM'
    return 'LOW'


def save_incident(source, risk, action, findings, text_preview):
    """Save a scan result to the database as an Incident."""
    Incident.objects.create(
        source=source,
        risk_level=risk,
        action=action,
        findings_count=len(findings),
        text_preview=text_preview[:200],
        findings_json=json.dumps(findings),
    )


# ─────────────────────────────────────────────
# API ENDPOINTS
# ─────────────────────────────────────────────

def api_status(request):
    """Health check endpoint — frontend polls this every 10s."""
    return JsonResponse({'status': 'DLP Lite Django Backend Running', 'version': '2.0'})


@csrf_exempt
@require_http_methods(['POST'])
def api_scan_text(request):
    """Scan raw text for sensitive data. Saves incident to DB."""
    try:
        body = json.loads(request.body)
        text = body.get('text', '').strip()
    except (json.JSONDecodeError, AttributeError):
        return JsonResponse({'error': 'Invalid JSON body'}, status=400)

    if not text:
        return JsonResponse({'error': 'No text provided'}, status=400)

    findings  = scan_content(text)
    risk      = get_risk_level(findings)
    action    = 'BLOCKED' if risk in ['CRITICAL', 'HIGH'] else 'ALLOWED'
    message   = (
        f'Scan complete. {len(findings)} policy violation(s) found.'
        if findings else
        'No sensitive data detected. Content is clean.'
    )

    save_incident(
        source='Text Input',
        risk=risk,
        action=action,
        findings=findings,
        text_preview=text[:100],
    )

    return JsonResponse({
        'status':         'scanned',
        'risk_level':     risk,
        'action':         action,
        'total_findings': len(findings),
        'findings':       findings,
        'message':        message,
    })


@csrf_exempt
@require_http_methods(['POST'])
def api_scan_file(request):
    """Scan an uploaded file for sensitive data. Saves incident to DB."""
    if 'file' not in request.FILES:
        return JsonResponse({'error': 'No file uploaded'}, status=400)

    uploaded_file = request.FILES['file']
    filename      = uploaded_file.name

    try:
        content = uploaded_file.read().decode('utf-8', errors='ignore')
    except Exception as e:
        return JsonResponse({'error': f'Cannot read file: {str(e)}'}, status=400)

    findings  = scan_content(content)
    risk      = get_risk_level(findings)
    action    = 'BLOCKED' if risk in ['CRITICAL', 'HIGH'] else 'ALLOWED'
    message   = (
        f'File scan complete. {len(findings)} policy violation(s) found.'
        if findings else
        'File is clean. No sensitive data detected.'
    )

    save_incident(
        source=f'File: {filename}',
        risk=risk,
        action=action,
        findings=findings,
        text_preview=filename,
    )

    return JsonResponse({
        'status':         'scanned',
        'filename':       filename,
        'risk_level':     risk,
        'action':         action,
        'total_findings': len(findings),
        'findings':       findings,
        'message':        message,
    })


@require_http_methods(['GET'])
def api_incidents(request):
    """Return all incidents from the database (newest first)."""
    incidents = Incident.objects.all()
    data = []
    for inc in incidents:
        data.append({
            'id':             inc.id,
            'timestamp':      inc.get_timestamp_str(),
            'source':         inc.source,
            'risk':           inc.risk_level,
            'action':         inc.action,
            'findings_count': inc.findings_count,
            'text_preview':   inc.text_preview,
        })
    return JsonResponse({'total': len(data), 'incidents': data})


@csrf_exempt
@require_http_methods(['DELETE'])
def api_incidents_clear(request):
    """Delete ALL incidents from the database."""
    count, _ = Incident.objects.all().delete()
    return JsonResponse({'message': f'Cleared {count} incident(s) from database.'})


@require_http_methods(['GET'])
def api_policies(request):
    """Return all DLP policy rules from the database."""
    policies = DLPPolicy.objects.filter(is_active=True)
    rules = []
    for p in policies:
        rules.append({
            'id':          p.id,
            'name':        p.name,
            'severity':    p.severity,
            'category':    p.category,
            'description': p.description,
        })
    return JsonResponse({'total': len(rules), 'rules': rules})


@require_http_methods(['GET'])
def api_stats(request):
    """Return dashboard statistics computed from the database."""
    total    = Incident.objects.count()
    blocked  = Incident.objects.filter(action='BLOCKED').count()
    allowed  = Incident.objects.filter(action='ALLOWED').count()
    critical = Incident.objects.filter(risk_level='CRITICAL').count()
    return JsonResponse({
        'total_scans':    total,
        'blocked':        blocked,
        'allowed':        allowed,
        'critical_alerts': critical,
    })
