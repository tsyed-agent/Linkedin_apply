// ── ATS Dashboard Application Logic ──────────────────────────────────────────
const API = '';  // same origin
let allJobs = [];
let currentTab = 'active'; // 'active' | 'archived'

// ── Init ─────────────────────────────────────────────────────────────────────
async function init() {
  try {
    const res = await fetch(`${API}/api/jobs`);
    const data = await res.json();
    allJobs = data.jobs || [];
  } catch(e) {
    console.error('Failed to load jobs:', e);
    allJobs = [];
  }
  renderAll();
}

// ── Render everything ────────────────────────────────────────────────────────
function renderAll() {
  renderStats();
  renderTabs();
  if (currentTab === 'active') {
    renderActiveJobs();
  } else {
    renderArchive();
  }
}

// ── Stats ────────────────────────────────────────────────────────────────────
function renderStats() {
  const active = allJobs.filter(j => j.status !== 'archived');
  const fire = active.filter(j => j.tier === 'fire').length;
  const star = active.filter(j => j.tier === 'star').length;
  const warn = active.filter(j => j.tier === 'warn').length;
  const applied = allJobs.filter(j => j.applied).length;
  const approved = allJobs.filter(j => j.status === 'approved').length;
  const archived = allJobs.filter(j => j.status === 'archived').length;

  document.getElementById('stats-bar').innerHTML = `
    <div class="stat-pill">Total <span>${active.length}</span></div>
    <div class="stat-pill" style="color:var(--fire)">🔥 Top <span>${fire}</span></div>
    <div class="stat-pill" style="color:var(--star)">🌟 Strong <span>${star}</span></div>
    <div class="stat-pill" style="color:var(--warn)">⚠️ Stretch <span>${warn}</span></div>
    <div class="stat-pill" style="color:var(--green)">✓ Applied <span>${applied}</span></div>
    <div class="stat-pill" style="color:var(--green)">✓ Approved <span>${approved}</span></div>
    <div class="stat-pill" style="color:var(--muted)">📦 Archived <span>${archived}</span></div>
  `;
}

// ── Tabs ─────────────────────────────────────────────────────────────────────
function renderTabs() {
  const archivedCount = allJobs.filter(j => j.status === 'archived').length;
  const activeCount = allJobs.filter(j => j.status !== 'archived').length;
  document.getElementById('tabs-bar').innerHTML = `
    <button class="tab-btn ${currentTab === 'active' ? 'active' : ''}" onclick="switchTab('active')">
      Active Jobs<span class="badge">${activeCount}</span>
    </button>
    <button class="tab-btn ${currentTab === 'archived' ? 'active' : ''}" onclick="switchTab('archived')">
      📦 Archive<span class="badge">${archivedCount}</span>
    </button>
  `;
}

function switchTab(tab) {
  currentTab = tab;
  renderAll();
}

// ── Filter & Sort helpers ────────────────────────────────────────────────────
function getFilteredJobs(jobs) {
  const q = (document.getElementById('search')?.value || '').toLowerCase();
  const tierF = document.getElementById('tierFilter')?.value || '';
  const statusF = document.getElementById('statusFilter')?.value || '';
  const sortV = document.getElementById('sort')?.value || 'default';

  let filtered = jobs.filter(j => {
    const matchSearch = !q || j.title.toLowerCase().includes(q) || j.company.toLowerCase().includes(q) || (j.rationale||'').toLowerCase().includes(q);
    const matchTier = !tierF || j.tier === tierF;
    let matchStatus = true;
    if (statusF === 'approved') matchStatus = j.status === 'approved';
    else if (statusF === 'pending') matchStatus = j.status === 'active' && !j.applied;
    else if (statusF === 'applied') matchStatus = j.applied;
    return matchSearch && matchTier && matchStatus;
  });

  if (sortV === 'score-desc') filtered.sort((a,b) => b.score - a.score);
  else if (sortV === 'score-asc') filtered.sort((a,b) => a.score - b.score);

  return filtered;
}

// ── Render Active Jobs ───────────────────────────────────────────────────────
function renderActiveJobs() {
  const container = document.getElementById('main-content');
  const activeJobs = allJobs.filter(j => j.status !== 'archived');
  const filtered = getFilteredJobs(activeJobs);

  const tiers = [
    { key: 'fire', label: '🔥 Top Matches', range: '80% – 100%' },
    { key: 'star', label: '🌟 Strong Contenders', range: '60% – 79%' },
    { key: 'warn', label: '⚠️ Stretch / Low', range: '< 60%' },
  ];

  let html = '';
  for (const tier of tiers) {
    const tierJobs = filtered.filter(j => j.tier === tier.key);
    if (tierJobs.length === 0) continue;

    html += `
    <section class="tier-section" id="section-${tier.key}">
      <div class="tier-header" onclick="toggleTier('${tier.key}')">
        <span class="chevron" id="chevron-${tier.key}">▼</span>
        <h2>${tier.label}</h2>
        <span class="tier-count">${tier.range} · ${tierJobs.length} jobs</span>
      </div>
      <div id="tier-body-${tier.key}">
        <table class="job-table">
          <tbody>
            ${tierJobs.map(j => renderJobRow(j)).join('')}
          </tbody>
        </table>
      </div>
    </section>`;
  }

  if (filtered.length === 0) {
    html = '<div class="empty-state">No jobs match your filters.</div>';
  }

  container.innerHTML = html;
}

// ── Render Archive ───────────────────────────────────────────────────────────
function renderArchive() {
  const container = document.getElementById('main-content');
  const archived = allJobs.filter(j => j.status === 'archived');

  if (archived.length === 0) {
    container.innerHTML = '<div class="empty-state">No archived jobs. Jobs you disapprove will appear here.</div>';
    return;
  }

  container.innerHTML = `
    <section class="archive-section">
      <div class="tier-header">
        <h2>📦 Archived Jobs</h2>
        <span class="tier-count">${archived.length} jobs</span>
      </div>
      <table class="job-table">
        <tbody>
          ${archived.map(j => renderArchiveRow(j)).join('')}
        </tbody>
      </table>
    </section>
  `;
}

// ── Render a single job row ──────────────────────────────────────────────────
function renderJobRow(job) {
  const scoreClass = job.tier === 'fire' ? 'score-fire' : job.tier === 'star' ? 'score-star' : 'score-warn';
  const rowClass = `job-row tier-${job.tier}${job.status === 'approved' ? ' approved' : ''}${job.applied ? ' applied-row' : ''}`;

  const titleHtml = job.url
    ? `<a href="${esc(job.url)}" target="_blank" onclick="event.stopPropagation()">${esc(job.title)}</a>`
    : esc(job.title);

  return `
    <tr class="${rowClass}" onclick="toggleExpand('${esc(job.id)}')" id="row-${esc(job.id)}">
      <td style="width:52px;text-align:center">
        <div class="score-badge ${scoreClass}">${job.score}%</div>
      </td>
      <td class="job-title-cell">${titleHtml}</td>
      <td class="company-cell">${esc(job.company)}</td>
      <td class="file-cell" onclick="event.stopPropagation()">
        ${renderFileSlot(job, 'resume')}
      </td>
      <td class="file-cell" onclick="event.stopPropagation()">
        ${renderFileSlot(job, 'cover_letter')}
      </td>
      <td class="actions-cell" onclick="event.stopPropagation()">
        ${job.url ? `<a class="apply-link" href="${esc(job.url)}" target="_blank">Apply ↗</a>` : ''}
        <button class="action-btn ${job.applied ? 'btn-applied' : ''}" onclick="toggleApplied('${esc(job.id)}')">${job.applied ? '✓ Applied' : '○ Applied'}</button>
        ${job.status !== 'approved' ? `<button class="action-btn btn-approve" onclick="approveJob('${esc(job.id)}')">✓</button>` : '<button class="action-btn btn-applied" disabled>Approved</button>'}
        <button class="action-btn btn-disapprove" onclick="disapproveJob('${esc(job.id)}')">✗</button>
      </td>
    </tr>
    <tr class="expand-row" id="expand-${esc(job.id)}">
      <td colspan="6">
        <div class="expand-content">
          <div class="rationale">${esc(job.rationale || 'No rationale available.')}</div>
          <div class="desc-label">Job Description (paste or edit)</div>
          <textarea class="desc-area" id="desc-${esc(job.id)}" placeholder="Paste the full job description here…">${esc(job.description || '')}</textarea>
          <button class="save-desc-btn" onclick="saveDescription('${esc(job.id)}')">Save Description</button>
        </div>
      </td>
    </tr>
  `;
}

function renderArchiveRow(job) {
  const scoreClass = job.tier === 'fire' ? 'score-fire' : job.tier === 'star' ? 'score-star' : 'score-warn';
  return `
    <tr class="job-row tier-${job.tier}">
      <td style="width:52px;text-align:center">
        <div class="score-badge ${scoreClass}">${job.score}%</div>
      </td>
      <td class="job-title-cell">${esc(job.title)}</td>
      <td class="company-cell">${esc(job.company)}</td>
      <td class="file-cell">${renderFileSlot(job, 'resume')}</td>
      <td class="file-cell">${renderFileSlot(job, 'cover_letter')}</td>
      <td class="actions-cell" onclick="event.stopPropagation()">
        <button class="action-btn btn-restore" onclick="restoreJob('${esc(job.id)}')">↩ Restore</button>
      </td>
    </tr>
  `;
}

// ── File slot rendering ──────────────────────────────────────────────────────
function renderFileSlot(job, type) {
  const filePath = type === 'resume' ? job.resume_file : job.cover_letter_file;
  const label = type === 'resume' ? 'Resume' : 'Cover Letter';

  if (filePath) {
    const fname = filePath.split('/').pop();
    const ext = fname.split('.').pop().toLowerCase();
    const canPreview = ext === 'pdf';
    return `
      <div class="file-pill">
        <span class="fname" title="${esc(fname)}">${esc(fname)}</span>
        ${canPreview ? `<button class="view-btn" onclick="quickView('${esc(filePath)}', '${esc(fname)}')" title="Quick View">👁</button>` : `<a class="view-btn" href="/files/${esc(filePath)}" download title="Download">⬇</a>`}
        <button class="remove-btn" onclick="removeFile('${esc(job.id)}', '${type}')" title="Remove">×</button>
      </div>
    `;
  }

  return `
    <label class="file-empty">
      <span>+ ${label}</span>
      <input type="file" accept=".pdf,.docx,.doc,.md,.txt" onchange="uploadFile('${esc(job.id)}', '${type}', this)" />
    </label>
  `;
}

// ── Expand/collapse ──────────────────────────────────────────────────────────
function toggleExpand(id) {
  const row = document.getElementById(`expand-${id}`);
  if (row) row.classList.toggle('open');
}

function toggleTier(key) {
  const body = document.getElementById(`tier-body-${key}`);
  const chevron = document.getElementById(`chevron-${key}`);
  if (body.style.display === 'none') {
    body.style.display = '';
    chevron.classList.remove('collapsed');
  } else {
    body.style.display = 'none';
    chevron.classList.add('collapsed');
  }
}

// ── API calls ────────────────────────────────────────────────────────────────
async function toggleApplied(id) {
  try {
    const res = await fetch(`${API}/api/jobs/${id}/applied`, { method: 'POST' });
    const data = await res.json();
    const job = allJobs.find(j => j.id === id);
    if (job) job.applied = data.job.applied;
    renderAll();
    showToast(data.job.applied ? '✓ Marked as applied' : 'Unmarked');
  } catch(e) {
    showToast('Error updating status');
  }
}

async function approveJob(id) {
  try {
    await fetch(`${API}/api/jobs/${id}/approve`, { method: 'POST' });
    const job = allJobs.find(j => j.id === id);
    if (job) { job.status = 'approved'; job.approved = true; }
    renderAll();
    showToast('✓ Approved');
  } catch(e) {
    showToast('Error approving');
  }
}

async function disapproveJob(id) {
  const row = document.getElementById(`row-${id}`);
  const expandRow = document.getElementById(`expand-${id}`);
  if (row) row.classList.add('fade-out');
  if (expandRow) expandRow.classList.add('fade-out');

  try {
    await fetch(`${API}/api/jobs/${id}/disapprove`, { method: 'POST' });
    const job = allJobs.find(j => j.id === id);
    if (job) { job.status = 'archived'; job.approved = false; }
  } catch(e) {
    showToast('Error archiving');
  }

  setTimeout(() => renderAll(), 450);
  showToast('📦 Moved to archive');
}

async function restoreJob(id) {
  try {
    await fetch(`${API}/api/jobs/${id}/restore`, { method: 'POST' });
    const job = allJobs.find(j => j.id === id);
    if (job) { job.status = 'active'; job.approved = null; job.archived_at = null; }
    renderAll();
    showToast('↩ Restored');
  } catch(e) {
    showToast('Error restoring');
  }
}

async function saveDescription(id) {
  const textarea = document.getElementById(`desc-${id}`);
  if (!textarea) return;
  try {
    await fetch(`${API}/api/jobs/${id}/description`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ description: textarea.value })
    });
    const job = allJobs.find(j => j.id === id);
    if (job) job.description = textarea.value;
    showToast('Description saved');
  } catch(e) {
    showToast('Error saving description');
  }
}

async function uploadFile(jobId, type, input) {
  const file = input.files[0];
  if (!file) return;

  const fd = new FormData();
  fd.append('type', type);
  fd.append('file', file);

  try {
    const res = await fetch(`${API}/api/jobs/${jobId}/upload`, { method: 'POST', body: fd });
    const data = await res.json();
    if (data.ok) {
      const job = allJobs.find(j => j.id === jobId);
      if (job) job[`${type}_file`] = data.path;
      renderAll();
      showToast(`${type === 'resume' ? 'Resume' : 'Cover letter'} uploaded`);
    } else {
      showToast(`Error: ${data.error}`);
    }
  } catch(e) {
    showToast('Upload failed');
  }
}

async function removeFile(jobId, type) {
  try {
    await fetch(`${API}/api/jobs/${jobId}/file/${type}`, { method: 'DELETE' });
    const job = allJobs.find(j => j.id === jobId);
    if (job) job[`${type}_file`] = null;
    renderAll();
    showToast('File removed');
  } catch(e) {
    showToast('Error removing file');
  }
}

// ── Quick View Modal ─────────────────────────────────────────────────────────
function quickView(filePath, fileName) {
  const overlay = document.getElementById('modal-overlay');
  const title = document.getElementById('modal-title');
  const body = document.getElementById('modal-body');

  title.textContent = fileName;
  const ext = fileName.split('.').pop().toLowerCase();

  if (ext === 'pdf') {
    body.innerHTML = `<iframe src="/files/${filePath}"></iframe>`;
  } else {
    body.innerHTML = `
      <div class="modal-fallback">
        <div style="font-size:2.5rem">📄</div>
        <div>${fileName}</div>
        <a href="/files/${filePath}" download>Download to Preview</a>
      </div>
    `;
  }

  overlay.classList.add('open');
}

function closeModal() {
  const overlay = document.getElementById('modal-overlay');
  overlay.classList.remove('open');
  document.getElementById('modal-body').innerHTML = '';
}

document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') closeModal();
});

// ── Toast ────────────────────────────────────────────────────────────────────
let toastTimer;
function showToast(msg) {
  const el = document.getElementById('toast');
  el.textContent = msg;
  el.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove('show'), 2200);
}

// ── HTML escaping ────────────────────────────────────────────────────────────
function esc(s) {
  if (!s) return '';
  const d = document.createElement('div');
  d.textContent = s;
  return d.innerHTML;
}

// ── Filter trigger ───────────────────────────────────────────────────────────
function applyFilters() {
  renderAll();
}

// ── Boot ─────────────────────────────────────────────────────────────────────
init();
