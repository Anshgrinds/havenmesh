/**
 * HavenMesh Client Application.
 * 100% Offline Vanilla JS — Zero External Dependencies.
 */

// State
let currentTab = 'triage';
let allSosRequests = [];
let allPersons = [];
let allResources = [];
let allBulletins = [];
let allProtocols = [];

// Theme State: 'tactical' (dark), 'amber' (night vision), 'alert' (red alert)
const themes = ['tactical', 'amber', 'alert'];
let currentThemeIndex = 0;

// Audio & Metronome State
let audioCtx = null;
let sirenOsc = null;
let sirenGain = null;
let sirenLfo = null;
let isSirenActive = false;

let cprInterval = null;
let isCprActive = false;

let morseInterval = null;
let isMorseActive = false;

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
  initStation();
  loadStats();
  loadBulletins();
  loadSosList();
  loadPersonsList();
  loadResourcesList();
  loadCompendium();
  loadQr();

  // Polling every 5 seconds for live multi-user incident dispatch updates
  setInterval(() => {
    loadStats();
    if (currentTab === 'triage') loadSosList();
    if (currentTab === 'persons') loadPersonsList();
    if (currentTab === 'resources') loadResourcesList();
  }, 5000);
});

// Station Info & Config
async function initStation() {
  try {
    const res = await fetch('/api/config');
    if (res.ok) {
      const data = await res.json();
      document.getElementById('header-station-name').innerText = data.station_name || 'Primary Haven Outpost';
      document.getElementById('header-node-id').innerText = data.node_id || 'haven-node';
    }
  } catch (e) {
    console.error('Config fetch error', e);
  }
}

// Stats & Badges
async function loadStats() {
  try {
    const res = await fetch('/api/status');
    if (res.ok) {
      const stats = await res.json();
      document.getElementById('stat-immediate-count').innerText = stats.immediate_triage_count || 0;
      document.getElementById('stat-active-sos').innerText = stats.active_sos_count || 0;
      document.getElementById('stat-safe-count').innerText = stats.persons_safe_count || 0;
      document.getElementById('stat-missing-count').innerText = stats.persons_missing_count || 0;
      document.getElementById('stat-supplies-count').innerText = stats.active_resources_count || 0;

      document.getElementById('badge-immediate-count').innerText = stats.immediate_triage_count || 0;
      document.getElementById('badge-persons-count').innerText = stats.persons_safe_count + stats.persons_missing_count || 0;
      document.getElementById('badge-resources-count').innerText = stats.active_resources_count || 0;
    }
  } catch (e) {
    console.error('Stats fetch error', e);
  }
}

// Bulletins
async function loadBulletins() {
  try {
    const res = await fetch('/api/bulletins');
    if (res.ok) {
      allBulletins = await res.json();
      const container = document.getElementById('bulletin-container');
      if (allBulletins.length === 0) {
        container.innerHTML = '';
        return;
      }
      container.innerHTML = allBulletins.slice(0, 2).map(b => `
        <div style="background: rgba(239, 68, 68, 0.12); border: 1px solid var(--accent-red); border-radius: var(--radius-sm); padding: 10px 14px; display: flex; align-items: flex-start; gap: 10px;">
          <span style="font-size: 1.2rem;">📢</span>
          <div style="flex: 1;">
            <strong style="color: var(--accent-red);">${escapeHtml(b.title)}</strong>
            <p style="font-size: 0.85rem; color: var(--text-secondary); margin-top: 2px;">${escapeHtml(b.content)}</p>
            <span style="font-size: 0.72rem; color: var(--text-muted);">Source: ${escapeHtml(b.source)} • ${formatDate(b.created_at)}</span>
          </div>
        </div>
      `).join('');
    }
  } catch (e) {
    console.error('Bulletins fetch error', e);
  }
}

// Navigation Tabs
function switchTab(tabId) {
  currentTab = tabId;
  document.querySelectorAll('.nav-tab').forEach(btn => {
    btn.classList.toggle('active', btn.dataset.tab === tabId);
  });
  document.querySelectorAll('.tab-content').forEach(section => {
    section.style.display = section.id === `tab-${tabId}` ? 'block' : 'none';
  });
}

// Theme Switcher (Tactical Dark, Amber Night Vision, Red Alert)
function cycleTheme() {
  currentThemeIndex = (currentThemeIndex + 1) % themes.length;
  const theme = themes[currentThemeIndex];
  document.body.className = '';
  if (theme === 'amber') {
    document.body.classList.add('theme-amber');
    document.getElementById('current-theme-label').innerText = 'Amber NV';
  } else if (theme === 'alert') {
    document.body.classList.add('theme-alert');
    document.getElementById('current-theme-label').innerText = 'Red Alert';
  } else {
    document.getElementById('current-theme-label').innerText = 'Tactical';
  }
}

// --- TAB 1: SOS & TRIAGE ---
async function loadSosList() {
  const triageFilter = document.getElementById('sos-triage-filter').value;
  let url = '/api/sos';
  if (triageFilter) url += `?triage=${triageFilter}`;
  try {
    const res = await fetch(url);
    if (res.ok) {
      allSosRequests = await res.json();
      renderSosList();
    }
  } catch (e) {
    console.error('Failed to load SOS list', e);
  }
}

function renderSosList() {
  const container = document.getElementById('sos-cards-grid');
  const query = (document.getElementById('sos-filter-input').value || '').toLowerCase();
  const filtered = allSosRequests.filter(s => 
    !query || 
    s.location.toLowerCase().includes(query) ||
    s.description.toLowerCase().includes(query) ||
    s.reporter_name.toLowerCase().includes(query)
  );

  if (filtered.length === 0) {
    container.innerHTML = `<div style="grid-column: 1 / -1; text-align: center; padding: 40px; color: var(--text-muted);">No emergency SOS calls matching current filters.</div>`;
    return;
  }

  container.innerHTML = filtered.map(s => {
    const triageClass = `triage-${s.triage_level.toLowerCase()}`;
    const badgeColor = s.triage_level === 'IMMEDIATE' ? 'badge-red' : (s.triage_level === 'DELAYED' ? 'badge-amber' : 'badge-green');
    const isResolved = s.status === 'RESOLVED';

    return `
      <div class="item-card ${triageClass}" style="${isResolved ? 'opacity: 0.6;' : ''}">
        <div class="card-header">
          <div>
            <div class="card-title">${escapeHtml(s.location)}</div>
            <div style="font-size: 0.78rem; color: var(--text-muted); margin-top: 2px;">
              Reported by: ${escapeHtml(s.reporter_name)} ${s.contact_info ? `(${escapeHtml(s.contact_info)})` : ''}
            </div>
          </div>
          <div class="badges-row">
            <span class="badge ${badgeColor}">${s.triage_level}</span>
            <span class="badge badge-gray">${escapeHtml(s.category)}</span>
          </div>
        </div>
        <div class="card-body">
          <p>${escapeHtml(s.description)}</p>
          <div style="font-size: 0.8rem; margin-top: 6px; color: var(--accent-amber);">
            👥 People affected: <strong>${s.num_people}</strong> • Status: <strong>${s.status}</strong>
          </div>
          ${s.responder_notes ? `<div style="margin-top: 6px; font-size: 0.78rem; background: var(--bg-surface); padding: 6px; border-radius: var(--radius-sm);">📝 Note: ${escapeHtml(s.responder_notes)}</div>` : ''}
        </div>
        <div class="card-meta">
          <span>${formatDate(s.updated_at)}</span>
          <div style="display: flex; gap: 6px;">
            ${s.status !== 'RESOLVED' ? `
              <button class="btn btn-outline btn-sm" onclick="updateSosStatus('${s.id}', 'RESOLVED')">✓ Mark Resolved</button>
            ` : `
              <button class="btn btn-outline btn-sm" onclick="updateSosStatus('${s.id}', 'OPEN')">Reopen</button>
            `}
          </div>
        </div>
      </div>
    `;
  }).join('');
}

async function updateSosStatus(id, newStatus) {
  try {
    const res = await fetch(`/api/sos/${id}/update`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ status: newStatus })
    });
    if (res.ok) {
      loadSosList();
      loadStats();
    }
  } catch (e) {
    alert('Failed to update status');
  }
}

async function submitSosRequest(event) {
  event.preventDefault();
  const payload = {
    triage_level: document.getElementById('sos-triage-select').value,
    category: document.getElementById('sos-category-select').value,
    num_people: parseInt(document.getElementById('sos-num-people').value, 10) || 1,
    location: document.getElementById('sos-location').value.trim(),
    reporter_name: document.getElementById('sos-reporter-name').value.trim() || 'Anonymous Survivor',
    contact_info: document.getElementById('sos-contact-info').value.trim(),
    description: document.getElementById('sos-description').value.trim(),
  };

  try {
    const res = await fetch('/api/sos', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    if (res.ok) {
      closeModal('sos-modal');
      document.getElementById('sos-form').reset();
      loadSosList();
      loadStats();
    } else {
      const err = await res.json();
      alert(`Error: ${err.error || 'Failed to submit SOS'}`);
    }
  } catch (e) {
    alert('Network error transmitting SOS call');
  }
}

// GPS Location Autofill
function fetchDeviceGps(targetInputId) {
  if (!navigator.geolocation) {
    alert('Geolocation not supported on this browser.');
    return;
  }
  navigator.geolocation.getCurrentPosition(
    pos => {
      const lat = pos.coords.latitude.toFixed(5);
      const lon = pos.coords.longitude.toFixed(5);
      const acc = Math.round(pos.coords.accuracy);
      document.getElementById(targetInputId).value = `GPS: ${lat}, ${lon} (±${acc}m)`;
    },
    err => {
      alert(`GPS unavailable: ${err.message}. Please type approximate street or landmarks.`);
    },
    { enableHighAccuracy: true, timeout: 10000, maximumAge: 0 }
  );
}

// --- TAB 2: SURVIVORS & MISSING REGISTRY ---
async function loadPersonsList() {
  const status = document.getElementById('persons-status-filter').value;
  const search = document.getElementById('persons-search-input').value;
  let params = new URLSearchParams();
  if (status) params.append('status', status);
  if (search) params.append('search', search);

  try {
    const res = await fetch(`/api/persons?${params.toString()}`);
    if (res.ok) {
      allPersons = await res.json();
      renderPersonsList();
    }
  } catch (e) {
    console.error('Failed to load persons list', e);
  }
}

function renderPersonsList() {
  const container = document.getElementById('persons-cards-grid');
  if (allPersons.length === 0) {
    container.innerHTML = `<div style="grid-column: 1 / -1; text-align: center; padding: 40px; color: var(--text-muted);">No records registered under this criteria.</div>`;
    return;
  }

  container.innerHTML = allPersons.map(p => {
    let badgeColor = 'badge-green';
    let statusLabel = 'Safe';
    if (p.status === 'MISSING') {
      badgeColor = 'badge-red';
      statusLabel = 'Missing';
    } else if (p.status === 'HOSPITALIZED') {
      badgeColor = 'badge-amber';
      statusLabel = 'Hospitalized';
    } else if (p.status === 'SEARCHING_FOR_FAMILY') {
      badgeColor = 'badge-blue';
      statusLabel = 'Seeking Family';
    }

    return `
      <div class="item-card">
        <div class="card-header">
          <div>
            <div class="card-title">${escapeHtml(p.full_name)}</div>
            <div style="font-size: 0.78rem; color: var(--text-muted); margin-top: 2px;">
              Age: ${p.age_group} • Reported by: ${escapeHtml(p.reported_by || 'Self')}
            </div>
          </div>
          <span class="badge ${badgeColor}">${statusLabel}</span>
        </div>
        <div class="card-body">
          ${p.current_location ? `<div>📍 Location: <strong>${escapeHtml(p.current_location)}</strong></div>` : ''}
          ${p.last_seen_location ? `<div style="font-size: 0.8rem; color: var(--text-muted);">Last seen: ${escapeHtml(p.last_seen_location)}</div>` : ''}
          ${p.family_contact ? `<div style="font-size: 0.8rem; margin-top: 4px;">Family Contact: ${escapeHtml(p.family_contact)}</div>` : ''}
          ${p.medical_needs ? `<div style="font-size: 0.8rem; color: var(--accent-red); margin-top: 4px;">⚠️ Medical: ${escapeHtml(p.medical_needs)}</div>` : ''}
          ${p.notes ? `<p style="font-size: 0.82rem; margin-top: 6px; color: var(--text-secondary);">${escapeHtml(p.notes)}</p>` : ''}
        </div>
        <div class="card-meta">
          <span>Updated: ${formatDate(p.updated_at)}</span>
        </div>
      </div>
    `;
  }).join('');
}

async function submitPerson(event) {
  event.preventDefault();
  const payload = {
    full_name: document.getElementById('person-name').value.trim(),
    status: document.getElementById('person-status').value,
    age_group: document.getElementById('person-age').value,
    current_location: document.getElementById('person-current-loc').value.trim(),
    last_seen_location: document.getElementById('person-last-seen').value.trim(),
    family_contact: document.getElementById('person-contact').value.trim(),
    notes: document.getElementById('person-notes').value.trim(),
  };

  try {
    const res = await fetch('/api/persons', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    if (res.ok) {
      closeModal('person-modal');
      document.getElementById('person-form').reset();
      loadPersonsList();
      loadStats();
    } else {
      const err = await res.json();
      alert(`Error: ${err.error || 'Failed to submit person record'}`);
    }
  } catch (e) {
    alert('Network error saving person record');
  }
}

// --- TAB 3: SUPPLIES & SHELTER ---
async function loadResourcesList() {
  const typeFilter = document.getElementById('resources-type-filter').value;
  let url = '/api/resources';
  if (typeFilter) url += `?type=${typeFilter}`;

  try {
    const res = await fetch(url);
    if (res.ok) {
      allResources = await res.json();
      renderResourcesList();
    }
  } catch (e) {
    console.error('Failed to load resources', e);
  }
}

function renderResourcesList() {
  const container = document.getElementById('resources-cards-grid');
  const query = (document.getElementById('resources-filter-input').value || '').toLowerCase();
  const filtered = allResources.filter(r => 
    !query || 
    r.title.toLowerCase().includes(query) || 
    r.location.toLowerCase().includes(query) ||
    r.resource_type.toLowerCase().includes(query)
  );

  if (filtered.length === 0) {
    container.innerHTML = `<div style="grid-column: 1 / -1; text-align: center; padding: 40px; color: var(--text-muted);">No supply stations found matching filter.</div>`;
    return;
  }

  container.innerHTML = filtered.map(r => {
    let badgeColor = 'badge-green';
    if (r.quantity_status === 'CRITICAL_LOW') badgeColor = 'badge-amber';
    if (r.quantity_status === 'DEPLETED') badgeColor = 'badge-red';

    return `
      <div class="item-card">
        <div class="card-header">
          <div>
            <div class="card-title">${escapeHtml(r.title)}</div>
            <div style="font-size: 0.8rem; color: var(--text-muted);">📍 ${escapeHtml(r.location)}</div>
          </div>
          <div class="badges-row">
            <span class="badge ${badgeColor}">${r.quantity_status.replace('_', ' ')}</span>
            <span class="badge badge-gray">${r.resource_type.replace('_', ' ')}</span>
          </div>
        </div>
        <div class="card-body">
          <div style="font-size: 0.85rem;">⏰ Hours: <strong>${escapeHtml(r.operating_hours || '24/7')}</strong></div>
          ${r.notes ? `<p style="margin-top: 6px; font-size: 0.82rem;">${escapeHtml(r.notes)}</p>` : ''}
        </div>
        <div class="card-meta">
          <span>Updated: ${formatDate(r.updated_at)}</span>
        </div>
      </div>
    `;
  }).join('');
}

async function submitResource(event) {
  event.preventDefault();
  const payload = {
    resource_type: document.getElementById('res-type').value,
    title: document.getElementById('res-title').value.trim(),
    location: document.getElementById('res-location').value.trim(),
    quantity_status: document.getElementById('res-quantity').value,
    operating_hours: document.getElementById('res-hours').value.trim() || '24/7',
    notes: document.getElementById('res-notes').value.trim()
  };

  try {
    const res = await fetch('/api/resources', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    if (res.ok) {
      closeModal('resource-modal');
      document.getElementById('resource-form').reset();
      loadResourcesList();
      loadStats();
    } else {
      const err = await res.json();
      alert(`Error: ${err.error || 'Failed to add supply point'}`);
    }
  } catch (e) {
    alert('Network error saving supply point');
  }
}

// --- TAB 4: SURVIVAL COMPENDIUM ---
async function loadCompendium() {
  const query = document.getElementById('compendium-search-input').value;
  let url = '/api/compendium';
  if (query) url += `?search=${encodeURIComponent(query)}`;

  try {
    const res = await fetch(url);
    if (res.ok) {
      allProtocols = await res.json();
      renderCompendium();
    }
  } catch (e) {
    console.error('Failed to load compendium', e);
  }
}

function renderCompendium() {
  const container = document.getElementById('compendium-cards-grid');
  if (allProtocols.length === 0) {
    container.innerHTML = `<div style="grid-column: 1 / -1; text-align: center; padding: 40px; color: var(--text-muted);">No survival protocols found matching query.</div>`;
    return;
  }

  container.innerHTML = allProtocols.map(p => `
    <div class="item-card" onclick="openProtocolModal('${p.id}')" style="cursor: pointer;">
      <div class="card-header">
        <div class="card-title">${escapeHtml(p.title)}</div>
        <span class="badge ${p.urgency.startsWith('CRITICAL') ? 'badge-red' : 'badge-amber'}">${p.urgency}</span>
      </div>
      <div class="card-body">
        <p>${escapeHtml(p.summary)}</p>
      </div>
      <div class="card-meta">
        <span style="color: var(--accent-cyan);">Tap to view full protocol →</span>
        <span>${p.steps.length} Steps</span>
      </div>
    </div>
  `).join('');
}

function openProtocolModal(protoId) {
  const proto = allProtocols.find(p => p.id === protoId);
  if (!proto) return;

  document.getElementById('proto-modal-title').innerText = proto.title;
  const body = document.getElementById('proto-modal-body');

  body.innerHTML = `
    <div style="background: rgba(239, 68, 68, 0.1); border-left: 3px solid var(--accent-red); padding: 10px; border-radius: var(--radius-sm);">
      <strong>Objective:</strong> ${escapeHtml(proto.summary)}
    </div>
    <div style="margin-top: 8px;">
      <h4 style="color: var(--text-primary); margin-bottom: 8px;">Action Steps:</h4>
      <ol style="padding-left: 20px; display: flex; flex-direction: column; gap: 8px;">
        ${proto.steps.map(s => `<li>${escapeHtml(s)}</li>`).join('')}
      </ol>
    </div>
    ${proto.warnings && proto.warnings.length > 0 ? `
      <div style="background: rgba(245, 158, 11, 0.15); border-left: 3px solid var(--accent-amber); padding: 10px; border-radius: var(--radius-sm); margin-top: 10px;">
        <strong style="color: var(--accent-amber);">⚠️ Critical Warnings:</strong>
        <ul style="padding-left: 18px; margin-top: 6px; display: flex; flex-direction: column; gap: 4px;">
          ${proto.warnings.map(w => `<li>${escapeHtml(w)}</li>`).join('')}
        </ul>
      </div>
    ` : ''}
  `;

  document.getElementById('protocol-modal').classList.remove('hidden');
}

// --- TAB 5: EMERGENCY BEACON (ACOUSTIC SIREN & MORSE STROBE) ---
function getAudioContext() {
  if (!audioCtx) {
    const AudioContextClass = window.AudioContext || window.webkitAudioContext;
    audioCtx = new AudioContextClass();
  }
  if (audioCtx.state === 'suspended') {
    audioCtx.resume();
  }
  return audioCtx;
}

function toggleAudioSiren() {
  const ctx = getAudioContext();
  const btnText = document.getElementById('siren-btn-text');
  const beaconText = document.getElementById('beacon-siren-label');

  if (isSirenActive) {
    // Stop Siren
    if (sirenOsc) {
      try { sirenOsc.stop(); sirenOsc.disconnect(); } catch (e) {}
    }
    if (sirenLfo) {
      try { sirenLfo.stop(); sirenLfo.disconnect(); } catch (e) {}
    }
    isSirenActive = false;
    btnText.innerText = 'Distress Siren';
    beaconText.innerText = '📢 Activate Acoustic Siren';
  } else {
    // Start High-Volume Piercing Acoustic Siren (1200Hz - 2800Hz sweep)
    isSirenActive = true;
    btnText.innerText = '⏹ STOP SIREN';
    beaconText.innerText = '⏹ DEACTIVATE ACOUSTIC SIREN';

    sirenOsc = ctx.createOscillator();
    sirenOsc.type = 'sawtooth';
    sirenOsc.frequency.setValueAtTime(1500, ctx.currentTime);

    // LFO modulator for piercing siren wail
    sirenLfo = ctx.createOscillator();
    sirenLfo.type = 'triangle';
    sirenLfo.frequency.setValueAtTime(1.5, ctx.currentTime); // 1.5 Hz frequency modulation

    const lfoGain = ctx.createGain();
    lfoGain.gain.setValueAtTime(800, ctx.currentTime);

    sirenGain = ctx.createGain();
    sirenGain.gain.setValueAtTime(0.85, ctx.currentTime);

    sirenLfo.connect(lfoGain);
    lfoGain.connect(sirenOsc.frequency);

    sirenOsc.connect(sirenGain);
    sirenGain.connect(ctx.destination);

    sirenOsc.start();
    sirenLfo.start();
  }
}

// Morse Optical Strobe (... --- ...)
function toggleMorseStrobe(start) {
  const overlay = document.getElementById('morse-strobe-overlay');
  if (!start || isMorseActive) {
    if (morseInterval) clearInterval(morseInterval);
    overlay.classList.remove('active');
    overlay.style.backgroundColor = '#000';
    isMorseActive = false;
    return;
  }

  isMorseActive = true;
  overlay.classList.add('active');

  // SOS Sequence: Dot=1, Dash=3, Gap=1, LetterGap=3, WordGap=7 units
  // Unit = 180ms
  const u = 180;
  const sequence = [
    // S: . . .
    { on: true, dur: u }, { on: false, dur: u },
    { on: true, dur: u }, { on: false, dur: u },
    { on: true, dur: u }, { on: false, dur: 3 * u },
    // O: - - -
    { on: true, dur: 3 * u }, { on: false, dur: u },
    { on: true, dur: 3 * u }, { on: false, dur: u },
    { on: true, dur: 3 * u }, { on: false, dur: 3 * u },
    // S: . . .
    { on: true, dur: u }, { on: false, dur: u },
    { on: true, dur: u }, { on: false, dur: u },
    { on: true, dur: u }, { on: false, dur: 7 * u }
  ];

  let seqIdx = 0;
  function step() {
    if (!isMorseActive) return;
    const item = sequence[seqIdx];
    overlay.style.backgroundColor = item.on ? '#ffffff' : '#000000';
    seqIdx = (seqIdx + 1) % sequence.length;
    setTimeout(step, item.dur);
  }
  step();
}

// Interactive CPR Metronome (110 BPM)
function toggleCprMetronome() {
  const heart = document.getElementById('cpr-heart-circle');
  const btn = document.getElementById('cpr-metronome-btn');
  const ctx = getAudioContext();

  if (isCprActive) {
    clearInterval(cprInterval);
    isCprActive = false;
    btn.innerText = '▶ Start CPR Metronome';
    heart.classList.remove('pulse');
  } else {
    isCprActive = true;
    btn.innerText = '⏹ Stop CPR Metronome';
    // 110 BPM = 60,000 / 110 = ~545.45 ms
    const intervalMs = 545.45;

    function playBeep() {
      // Audio click
      try {
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.frequency.setValueAtTime(880, ctx.currentTime);
        gain.gain.setValueAtTime(0.4, ctx.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.08);
        osc.connect(gain);
        gain.connect(ctx.destination);
        osc.start();
        osc.stop(ctx.currentTime + 0.08);
      } catch (e) {}

      // Visual pulse
      heart.classList.add('pulse');
      setTimeout(() => heart.classList.remove('pulse'), 120);
    }

    playBeep();
    cprInterval = setInterval(playBeep, intervalMs);
  }
}

// --- TAB 6: MESH SYNC & QR ---
async function loadQr() {
  try {
    const url = window.location.origin;
    const res = await fetch(`/api/qr?url=${encodeURIComponent(url)}`);
    if (res.ok) {
      const svgText = await res.text();
      document.getElementById('station-qr-box').innerHTML = svgText;
      document.getElementById('station-qr-url').innerText = url;
    }
  } catch (e) {
    console.error('Failed to load QR', e);
  }
}

async function exportSyncCapsule() {
  try {
    const res = await fetch('/api/sync/export');
    if (res.ok) {
      const capsule = await res.json();
      const blob = new Blob([JSON.stringify(capsule, null, 2)], { type: 'application/json' });
      const downloadUrl = URL.createObjectURL(blob);
      const a = document.createElement('a');
      const dateStr = new Date().toISOString().replace(/[:.]/g, '-').slice(0, 19);
      a.href = downloadUrl;
      a.download = `havenmesh-capsule-${dateStr}.json`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(downloadUrl);
    }
  } catch (e) {
    alert('Failed to export sync capsule');
  }
}

async function importSyncCapsule(event) {
  const file = event.target.files[0];
  if (!file) return;

  const reader = new FileReader();
  reader.onload = async (e) => {
    try {
      const capsuleData = JSON.parse(e.target.result);
      const res = await fetch('/api/sync/import', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(capsuleData)
      });
      const result = await res.json();
      const statusDiv = document.getElementById('sync-result-status');
      statusDiv.style.display = 'block';

      if (res.ok) {
        statusDiv.style.background = 'rgba(16, 185, 129, 0.15)';
        statusDiv.style.border = '1px solid var(--accent-green)';
        statusDiv.style.color = '#34d399';
        statusDiv.innerText = `✓ ${result.message} (Added/Updated: ${JSON.stringify(result.stats)})`;
        loadStats();
        loadSosList();
        loadPersonsList();
        loadResourcesList();
      } else {
        statusDiv.style.background = 'rgba(239, 68, 68, 0.15)';
        statusDiv.style.border = '1px solid var(--accent-red)';
        statusDiv.style.color = '#f87171';
        statusDiv.innerText = `✗ Import failed: ${result.error}`;
      }
    } catch (err) {
      alert(`Invalid capsule file: ${err.message}`);
    }
  };
  reader.readAsText(file);
}

// Modal Helpers
function openSosModal() { document.getElementById('sos-modal').classList.remove('hidden'); }
function openPersonModal() { document.getElementById('person-modal').classList.remove('hidden'); }
function openResourceModal() { document.getElementById('resource-modal').classList.remove('hidden'); }
function closeModal(id) { document.getElementById(id).classList.add('hidden'); }

// Formatting Helpers
function escapeHtml(str) {
  if (!str) return '';
  return String(str).replace(/[&<>'"]/g, tag => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', "'": '&#39;', '"': '&quot;'
  }[tag] || tag));
}

function formatDate(iso) {
  if (!iso) return '';
  try {
    const d = new Date(iso);
    return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) + ' ' + d.toLocaleDateString([], { month: 'short', day: 'numeric' });
  } catch (e) {
    return iso;
  }
}

// Service Worker Offline PWA Registration
if ('serviceWorker' in navigator) {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('/sw.js').catch(() => {});
  });
}
