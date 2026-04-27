// ─────────────────────────────────────────────
//  DLP LITE – CONTENT AWARE  |  app.js (Django)
//  Django version: API is on same server, same port.
//  No CORS needed. Uses Django CSRF token for POST/DELETE.
// ─────────────────────────────────────────────

// Django serves everything on http://localhost:8000
// API endpoints are at /api/... (same origin — no CORS needed!)
const API_BASE = '/api';

let selectedFileObj = null;

// ── CSRF TOKEN (injected by Django template) ───────────────
// CSRF_TOKEN is set in index.html via {{ csrf_token }}
function getCsrf() {
  return typeof CSRF_TOKEN !== 'undefined' ? CSRF_TOKEN : '';
}

// ── PAGE NAVIGATION ────────────────────────
document.querySelectorAll('.nav-item').forEach(item => {
  item.addEventListener('click', e => {
    e.preventDefault();
    navigateTo(item.dataset.page);
  });
});

function navigateTo(page) {
  document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));

  document.querySelector(`[data-page="${page}"]`).classList.add('active');
  document.getElementById(`page-${page}`).classList.add('active');

  const titles = {
    'dashboard': 'Dashboard',
    'scan-text': 'Scan Text',
    'scan-file': 'Scan File',
    'policies':  'Policy Rules',
    'incidents': 'Incident Log',
  };
  document.getElementById('pageTitle').textContent = titles[page] || page;

  if (page === 'dashboard') loadDashboard();
  if (page === 'policies')  loadPolicies();
  if (page === 'incidents') loadIncidents();
}

// ── BACKEND STATUS CHECK ───────────────────
async function checkBackend() {
  const dot  = document.querySelector('.status-dot');
  const text = document.getElementById('backendStatus');
  try {
    const r = await fetch(`${API_BASE}/status/`, { signal: AbortSignal.timeout(3000) });
    if (r.ok) {
      dot.className  = 'status-dot online';
      text.innerHTML = `<span class="status-dot online"></span> Django Server Online`;
      return true;
    }
  } catch {}
  dot.className  = 'status-dot offline';
  text.innerHTML = `<span class="status-dot offline"></span> Server Offline`;
  return false;
}

// ── DASHBOARD ─────────────────────────────
async function loadDashboard() {
  try {
    const [stats, incidents] = await Promise.all([
      fetch(`${API_BASE}/stats/`).then(r => r.json()),
      fetch(`${API_BASE}/incidents/`).then(r => r.json()),
    ]);

    document.getElementById('stat-total').textContent    = stats.total_scans;
    document.getElementById('stat-blocked').textContent  = stats.blocked;
    document.getElementById('stat-allowed').textContent  = stats.allowed;
    document.getElementById('stat-critical').textContent = stats.critical_alerts;

    const container = document.getElementById('dashboardIncidents');
    if (!incidents.incidents.length) {
      container.innerHTML = `<div class="empty-state"><i class="fa-solid fa-inbox"></i><p>No incidents yet. Run a scan!</p></div>`;
      return;
    }
    container.innerHTML = incidents.incidents.slice(0, 5).map(i => `
      <div class="incident-mini">
        <span class="source"><i class="fa-solid fa-circle-dot" style="color:${riskColor(i.risk)};margin-right:6px"></i>${i.source}</span>
        <span>${badgeHtml(i.risk, 'risk')}</span>
        <span>${badgeHtml(i.action, 'action')}</span>
        <span class="time">${i.timestamp}</span>
      </div>
    `).join('');
  } catch(e) {
    console.error(e);
  }
}

// ── SCAN TEXT ─────────────────────────────
async function scanText() {
  const text = document.getElementById('scanTextInput').value.trim();
  if (!text) { alert('Please enter some text to scan.'); return; }

  const resultBox = document.getElementById('scanTextResult');
  resultBox.className = 'result-box';
  resultBox.innerHTML = `<div class="loading"><i class="fa-solid fa-spinner fa-spin"></i> Scanning…</div>`;

  try {
    const res = await fetch(`${API_BASE}/scan/text/`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-CSRFToken': getCsrf(),         // Django requires this for POST
      },
      body: JSON.stringify({ text }),
    });
    const data = await res.json();
    renderResult(resultBox, data);
    loadDashboard();
  } catch(e) {
    resultBox.innerHTML = errorHtml('Cannot connect. Is Django running? Run: python manage.py runserver');
  }
}

function loadSample() {
  document.getElementById('scanTextInput').value =
`Hello team,

My name is Abinaya. Please find the sensitive details below:

Email: abinaya@cybersec.edu.in
Phone: 9876543210
Aadhaar: 1234 5678 9012
PAN Card: ABCPA1234E
Credit Card: 4111 1111 1111 1111
Password: admin_secret=P@ssw0rd!
API Key: api_key=sk-1234abcd5678efgh
SSN: 123-45-6789
Bank Acc: 123456789012

Server IP: 192.168.1.100
Repo: https://github.com/internal/secret-repo

Please handle with care.`;
}

function clearText() {
  document.getElementById('scanTextInput').value = '';
  document.getElementById('scanTextResult').className = 'result-box hidden';
}

// ── SCAN FILE ─────────────────────────────
function handleFileSelect(event) {
  const file = event.target.files[0];
  if (!file) return;
  selectedFileObj = file;

  const display = document.getElementById('selectedFile');
  display.classList.remove('hidden');
  display.innerHTML = `<i class="fa-solid fa-file-lines" style="color:var(--blue)"></i> <strong>${file.name}</strong> <span style="color:var(--muted)">(${(file.size/1024).toFixed(1)} KB)</span>`;
  document.getElementById('scanFileBtn').disabled = false;
}

const dropZone = document.getElementById('dropZone');
dropZone.addEventListener('dragover',  e => { e.preventDefault(); dropZone.classList.add('drag-over'); });
dropZone.addEventListener('dragleave', () => dropZone.classList.remove('drag-over'));
dropZone.addEventListener('drop', e => {
  e.preventDefault();
  dropZone.classList.remove('drag-over');
  const file = e.dataTransfer.files[0];
  if (file) {
    selectedFileObj = file;
    const display = document.getElementById('selectedFile');
    display.classList.remove('hidden');
    display.innerHTML = `<i class="fa-solid fa-file-lines" style="color:var(--blue)"></i> <strong>${file.name}</strong> <span style="color:var(--muted)">(${(file.size/1024).toFixed(1)} KB)</span>`;
    document.getElementById('scanFileBtn').disabled = false;
  }
});

async function scanFile() {
  if (!selectedFileObj) return;
  const resultBox = document.getElementById('scanFileResult');
  resultBox.className = 'result-box';
  resultBox.innerHTML = `<div class="loading"><i class="fa-solid fa-spinner fa-spin"></i> Scanning file…</div>`;

  const formData = new FormData();
  formData.append('file', selectedFileObj);

  try {
    const res = await fetch(`${API_BASE}/scan/file/`, {
      method: 'POST',
      headers: { 'X-CSRFToken': getCsrf() },  // Django CSRF for file upload
      body: formData,
      // NOTE: Do NOT set Content-Type here — browser sets multipart boundary automatically
    });
    const data = await res.json();
    renderResult(resultBox, data);
    loadDashboard();
  } catch(e) {
    resultBox.innerHTML = errorHtml('Cannot connect. Is Django running? Run: python manage.py runserver');
  }
}

function clearFile() {
  selectedFileObj = null;
  document.getElementById('fileInput').value = '';
  document.getElementById('selectedFile').classList.add('hidden');
  document.getElementById('scanFileBtn').disabled = true;
  document.getElementById('scanFileResult').className = 'result-box hidden';
}

// ── RENDER RESULTS ────────────────────────
function renderResult(box, data) {
  const risk   = (data.risk_level || 'SAFE').toLowerCase();
  const action = data.action || 'ALLOWED';

  const icon = risk === 'safe'     ? 'fa-circle-check'
             : risk === 'critical' ? 'fa-skull-crossbones'
             : risk === 'high'     ? 'fa-triangle-exclamation'
             : 'fa-circle-exclamation';

  let findingsHtml = '';
  if (data.findings && data.findings.length) {
    findingsHtml = data.findings.map(f => `
      <div class="finding-item">
        <div class="finding-icon" style="color:${severityColor(f.severity)}">
          <i class="fa-solid fa-circle-dot"></i>
        </div>
        <div class="finding-details">
          <div class="finding-name">${f.rule} <span class="badge badge-${f.severity.toLowerCase()}">${f.severity}</span></div>
          <div class="finding-meta">${f.description} · Category: <strong>${f.category}</strong> · Found: <strong>${f.count}</strong> match(es)</div>
          ${f.samples.length ? `<div class="finding-samples">Samples: ${f.samples.join(' | ')}</div>` : ''}
        </div>
      </div>
    `).join('');
  } else {
    findingsHtml = `<div class="empty-state" style="padding:20px"><i class="fa-solid fa-circle-check" style="color:var(--green)"></i><p>No sensitive data detected. Content is clean!</p></div>`;
  }

  box.className = 'result-box';
  box.innerHTML = `
    <div class="result-header ${risk}">
      <span><i class="fa-solid ${icon}"></i>&nbsp; ${data.message}</span>
      <div style="display:flex;gap:8px">
        ${badgeHtml(data.risk_level, 'risk')}
        ${badgeHtml(action, 'action')}
      </div>
    </div>
    <div class="result-body">${findingsHtml}</div>
  `;
}

// ── POLICIES ──────────────────────────────
async function loadPolicies() {
  const container = document.getElementById('policiesList');
  try {
    const data = await fetch(`${API_BASE}/policies/`).then(r => r.json());
    container.innerHTML = data.rules.map(r => `
      <div class="policy-card">
        <div class="policy-card-header">
          <div class="policy-name">${r.name}</div>
          <span class="badge badge-${r.severity.toLowerCase()}">${r.severity}</span>
        </div>
        <div class="policy-cat"><i class="fa-solid fa-tag"></i> ${r.category}</div>
        <div class="policy-desc">${r.description}</div>
      </div>
    `).join('');
  } catch(e) {
    container.innerHTML = errorHtml('Cannot load policies. Is Django running?');
  }
}

// ── INCIDENTS ─────────────────────────────
async function loadIncidents() {
  const container = document.getElementById('incidentsList');
  try {
    const data = await fetch(`${API_BASE}/incidents/`).then(r => r.json());
    if (!data.incidents.length) {
      container.innerHTML = `<div class="empty-state"><i class="fa-solid fa-inbox"></i><p>No incidents logged yet.</p></div>`;
      return;
    }
    container.innerHTML = `
      <table>
        <thead><tr>
          <th>#</th><th>Timestamp</th><th>Source</th>
          <th>Risk Level</th><th>Action</th><th>Findings</th>
        </tr></thead>
        <tbody>
          ${data.incidents.map(i => `
            <tr>
              <td class="id-cell">#${i.id}</td>
              <td>${i.timestamp}</td>
              <td style="max-width:200px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${i.source}</td>
              <td>${badgeHtml(i.risk, 'risk')}</td>
              <td>${badgeHtml(i.action, 'action')}</td>
              <td style="color:var(--muted)">${i.findings_count} violation(s)</td>
            </tr>
          `).join('')}
        </tbody>
      </table>
    `;
  } catch(e) {
    container.innerHTML = errorHtml('Cannot load incidents. Is Django running?');
  }
}

async function clearIncidents() {
  if (!confirm('Clear all incident logs from database?')) return;
  await fetch(`${API_BASE}/incidents/clear/`, {
    method: 'DELETE',
    headers: { 'X-CSRFToken': getCsrf() },
  });
  loadIncidents();
  loadDashboard();
}

// ── HELPERS ───────────────────────────────
function badgeHtml(value, type) {
  const v = (value || '').toLowerCase();
  if (type === 'risk') {
    const cls = v === 'safe' ? 'safe' : v === 'critical' ? 'critical' : v === 'high' ? 'high' : v === 'medium' ? 'medium' : 'low';
    return `<span class="badge badge-${cls}">${value}</span>`;
  }
  if (type === 'action') {
    return `<span class="badge badge-${v === 'blocked' ? 'blocked' : 'allowed'}">${value}</span>`;
  }
  return `<span class="badge">${value}</span>`;
}

function riskColor(risk) {
  const map = { CRITICAL: '#ff4040', HIGH: '#f85149', MEDIUM: '#d29922', LOW: '#3fb950', SAFE: '#3fb950' };
  return map[risk] || '#8b949e';
}

function severityColor(sev) {
  const map = { CRITICAL: '#ff4040', HIGH: '#f85149', MEDIUM: '#d29922', LOW: '#3fb950' };
  return map[sev] || '#8b949e';
}

function errorHtml(msg) {
  return `<div class="empty-state" style="background:var(--bg2);border:1px solid var(--border);border-radius:10px;padding:30px">
    <i class="fa-solid fa-plug-circle-xmark" style="color:var(--red)"></i>
    <p style="color:var(--red);margin-top:8px">${msg}</p>
  </div>`;
}

// ── INIT ──────────────────────────────────
(async function init() {
  await checkBackend();
  loadDashboard();
  setInterval(checkBackend, 10000);
})();
