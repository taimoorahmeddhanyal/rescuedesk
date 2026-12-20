let currentFilter = "ALL";
let lastSpokenCode = null;
window.lastIncidents = [];
window.localFallbackIncidents = window.localFallbackIncidents || [];

const DEMO_STORAGE_KEY = "rescuedesk_demo_incidents_v4";

const sevClass = (s) => {
  const v = String(s || "P3");
  return v.startsWith("P1") ? "b-p1" : (v.startsWith("P2") ? "b-p2" : "b-p3");
};

const FALLBACK_CONTACTS = [
  { name: "Taimoor Ahmed", phone: "0323-0000000", shift: "24/7 Escalation", channel: "Phone & WhatsApp" },
  { name: "Jannat Ul Mawa", phone: "0315-0000000", shift: "Morning (08:00 - 16:00)", channel: "Phone & Radio" },
  { name: "Muhammad Arsalan", phone: "0325-0000000", shift: "Evening (16:00 - 00:00)", channel: "Phone & Dispatch" },
  { name: "Kiran Asif", phone: "0314-0000000", shift: "Support Desk", channel: "Hotline" },
  { name: "Muqadas Dua", phone: "0341-0000000", shift: "Coordination", channel: "Phone" },
  { name: "Noor ul Ain Fatima", phone: "0333-0000000", shift: "Coordination", channel: "Phone" },
  { name: "Rescue 1122 / Police", phone: "1122 / 15", shift: "24/7 Emergency", channel: "Hotline" }
];

function setText(id, value) {
  const el = document.getElementById(id);
  if (el) el.textContent = value;
}

function saveDemoStorage() {
  try {
    sessionStorage.setItem(DEMO_STORAGE_KEY, JSON.stringify(window.localFallbackIncidents));
  } catch (_) {}
}

function restoreDemoStorage() {
  if (window.localFallbackIncidents.length) return;
  try {
    const raw = sessionStorage.getItem(DEMO_STORAGE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw);
      if (Array.isArray(parsed)) window.localFallbackIncidents = parsed;
    }
  } catch (_) {}
}

function mergeIncidents(serverItems, localItems) {
  const map = new Map();
  const keyOf = (x) => String(x.code || x.id || `${x.hazard || x.hazard_type || "inc"}-${x.location || x.zone || ""}-${x.created_at || ""}`);
  (localItems || []).forEach(item => map.set(keyOf(item), item));
  (serverItems || []).forEach(item => {
    const k = keyOf(item);
    map.set(k, { ...(map.get(k) || {}), ...item });
  });
  return Array.from(map.values());
}

function recordSubmittedIncident(record) {
  restoreDemoStorage();
  const key = String(record.code || record.id);
  window.localFallbackIncidents = [
    record,
    ...window.localFallbackIncidents.filter(i => String(i.code || i.id) !== key)
  ];
  saveDemoStorage();
}
window.recordSubmittedIncident = recordSubmittedIncident;

function renderHistoryRows(items) {
  const h = document.getElementById("historyBody");
  if (!h) return;
  if (!items.length) {
    h.innerHTML = `<tr><td colspan="7" class="muted">No matching records.</td></tr>`;
    return;
  }
  h.innerHTML = items.map(x => `
    <tr>
      <td><strong>${x.code ?? x.id ?? "-"}</strong></td>
      <td>${x.zone ?? x.location ?? "-"}</td>
      <td>${x.hazard_type ?? x.hazard ?? "-"}</td>
      <td>${x.authenticity_pct ?? "-"}%</td>
      <td><span class="badge ${sevClass(x.severity)}">${x.severity || "P3"}</span></td>
      <td>${x.recommended_unit ?? x.unit ?? "Pending"}</td>
      <td><strong>${String(x.status || "").replace("_", " ")}</strong></td>
    </tr>
  `).join("");
}

async function loadMeta() {
  try {
    const meRes = await fetch("/api/v1/auth/me", { cache: "no-store" });
    if (meRes.ok) {
      const me = await meRes.json();
      if (me?.user?.full_name) setText("userLabel", me.user.full_name);
    }
  } catch (_) {}
}

async function decide(id, decision) {
  const idStr = String(id);
  const mappedStatus = decision === "DISPATCH" ? "DISPATCHED" : "REJECTED";
  if (!/^\d+$/.test(idStr)) {
    window.localFallbackIncidents = window.localFallbackIncidents.map(i =>
      String(i.id) === idStr
        ? { ...i, status: mappedStatus, unit: decision === "DISPATCH" ? "Rescue 1122 Active" : "Rejected" }
        : i
    );
    saveDemoStorage();
    await refreshAll();
    return;
  }
  try {
    await fetch(`/api/v1/incidents/${encodeURIComponent(idStr)}/decide`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ decision })
    });
  } catch (_) {}
  await refreshAll();
}

async function releaseUnit(unitName) {
  try { await fetch(`/api/v1/units/${encodeURIComponent(unitName)}/release`, { method: "POST" }); } catch (_) {}
  await refreshUnits();
}

async function refreshUnits() {
  try {
    const res = await fetch("/api/v1/units", { cache: "no-store" });
    if (!res.ok) return;
    const data = await res.json();
    const items = data.items || [];
    const avail = items.filter(u => u.status === "AVAILABLE").length;
    setText("kUnits", `${avail}/${items.length}`);
    const grid = document.getElementById("unitGrid");
    if (!grid) return;
    grid.innerHTML = items.map(u => `
      <div class="unit-item">
        <div><div class="unit-name">${u.unit_name}</div><div class="muted">${u.assigned_code ? `Assigned to ${u.assigned_code}` : "Ready"}</div></div>
        <span class="badge ${u.status === "AVAILABLE" ? "b-avail" : "b-busy"}">${u.status}</span>
      </div>
    `).join("");
  } catch (_) {}
}

async function refreshIncidents(speakNew = false) {
  restoreDemoStorage();
  let serverItems = [];
  let serverCounts = { pending_count: 0, dispatched_count: 0, rejected_count: 0 };

  try {
    const res = await fetch(`/api/v1/incidents?status=${encodeURIComponent(currentFilter)}`, { cache: "no-store" });
    if (res.ok) {
      const data = await res.json();
      serverItems = Array.isArray(data) ? data : (data.items || data.incidents || []);
      serverCounts = {
        pending_count: data.pending_count ?? 0,
        dispatched_count: data.dispatched_count ?? 0,
        rejected_count: data.rejected_count ?? 0
      };
    }
  } catch (_) {}

  let items = mergeIncidents(serverItems, window.localFallbackIncidents);
  const statusFilterEl = document.getElementById("status-filter");
  const statusVal = statusFilterEl ? statusFilterEl.value : currentFilter;
  if (statusVal && statusVal !== "ALL") {
    items = items.filter(i => String(i.status || "").toUpperCase() === statusVal.toUpperCase());
  }
  window.lastIncidents = items;

  const upper = (x) => String(x.status || "").toUpperCase();
  const pCount = Math.max(serverCounts.pending_count, items.filter(i => upper(i).includes("PENDING")).length);
  const dCount = Math.max(serverCounts.dispatched_count, items.filter(i => upper(i) === "DISPATCHED").length);
  const rCount = Math.max(serverCounts.rejected_count, items.filter(i => upper(i) === "REJECTED").length);

  setText("kPending", pCount);
  setText("kDispatched", dCount);
  setText("kRejected", rCount);

  const pill = document.getElementById("pendingPill");
  if (pill) {
    pill.textContent = `${pCount} Pending`;
    pill.className = pCount > 0 ? "notif-pill" : "notif-pill clear";
  }

  const q = document.getElementById("approvalQueue");
  if (q) {
    const pending = items.filter(i => upper(i).includes("PENDING"));
    if (speakNew && pending[0]?.code && pending[0].code !== lastSpokenCode) {
      lastSpokenCode = pending[0].code;
      window.RescueDeskVoice?.speakText(pending[0].approval_prompt);
    }
    q.innerHTML = pending.length
      ? pending.map(item => `<div class="feed-item"><strong>${item.code || item.id}</strong> · ${item.zone || item.location || "Pakistan"}</div>`).join("")
      : `<div class="feed-item" style="color:var(--muted);">No pending incidents.</div>`;
  }

  applySearchFilter();
}

function applySearchFilter() {
  const q = (document.getElementById("dashboard-search")?.value || "").trim().toLowerCase();
  const source = Array.isArray(window.lastIncidents) ? window.lastIncidents : [];
  const filtered = !q
    ? source
    : source.filter(i =>
        [i.id, i.code, i.hazard, i.hazard_type, i.location, i.zone, i.city, i.status, i.unit, i.recommended_unit]
          .some(v => String(v || "").toLowerCase().includes(q))
      );
  renderHistoryRows(filtered);
  if (typeof renderTableAndMap === "function") renderTableAndMap(filtered);
}

async function loadNotifications() {
  const list = document.getElementById("notif-list");
  try {
    const res = await fetch("/api/v1/notifications", { cache: "no-store" });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    setText("notif-count", data.unread_count ?? 0);
    if (!list) return;
    const items = data.items || [];
    list.innerHTML = items.length
      ? items.map(n => `<div class="feed-item" style="border-left-color:${n.is_read ? "#475569" : "var(--red)"};"><b>${n.title}</b> (${n.severity}) — <span style="color:var(--muted);">${n.created_at}</span><br>${n.message}</div>`).join("")
      : `<div style="color:var(--muted);">No new alerts yet.</div>`;
  } catch (_) {
    if (list) list.innerHTML = `<div style="color:var(--muted);">No alerts loaded right now.</div>`;
  }
}

function toggleNotifications() {
  const p = document.getElementById("notif-panel");
  if (!p) return;
  const hidden = window.getComputedStyle(p).display === "none";
  p.style.display = hidden ? "block" : "none";
  if (hidden) {
    loadNotifications();
    p.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }
}

async function markAllNotifsRead() {
  await fetch("/api/v1/notifications/read-all", { method: "POST" }).catch(() => {});
  loadNotifications();
}

async function loadFeedback() {
  try {
    const res = await fetch("/api/v1/feedback", { cache: "no-store" });
    if (!res.ok) return;
    const data = await res.json();
    setText("fb-stats", `Avg: ${data.avg_rating ?? 0}/5 • On-Time: ${data.on_time_pct ?? 0}%`);
    const box = document.getElementById("fb-list");
    if (!box) return;
    const items = data.items || [];
    box.innerHTML = items.length
      ? items.slice(0, 5).map(f => `<div class="feed-item"><b>#${f.incident_id || "General"}</b> — ⭐ ${f.rating}/5 (${f.on_time ? "Timely" : "Delayed"})<br>${f.comment || ""}</div>`).join("")
      : `<div style="color:var(--muted);">No feedback yet.</div>`;
  } catch (_) {}
}

async function submitFeedback(e) {
  e.preventDefault();
  const incId = document.getElementById("fb-incident")?.value.trim() || "0";
  const rating = Number(document.getElementById("fb-rating")?.value || 5);
  const on_time = document.getElementById("fb-ontime")?.value === "true";
  const comment = document.getElementById("fb-comment")?.value.trim() || "";
  const res = await fetch(`/api/v1/incidents/${encodeURIComponent(incId)}/feedback`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ rating, on_time, comment })
  });
  if (res.ok) {
    if (typeof showToast === "function") showToast("Feedback saved");
    const cEl = document.getElementById("fb-comment");
    if (cEl) cEl.value = "";
    loadFeedback();
  }
}

function renderAdminContacts(items) {
  const el = document.getElementById("admin-contacts-list");
  if (!el) return;
  const rows = Array.isArray(items) && items.length ? items : FALLBACK_CONTACTS;
  el.innerHTML = rows.map(c => `
    <div class="feed-item">
      <b>${c.name || "Duty Officer"}</b> — <span style="color:#5eead4;font-weight:700;">${c.phone || "1122"}</span><br>
      <span style="color:var(--muted);">${c.shift || "24/7"} • ${c.channel || "Phone"}</span>
    </div>
  `).join("");
}

async function loadAdminContacts() {
  renderAdminContacts(FALLBACK_CONTACTS);
  try {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), 3000);
    const res = await fetch("/api/v1/admin/contacts", { signal: ctrl.signal, cache: "no-store" });
    clearTimeout(timer);
    if (!res.ok) return;
    const data = await res.json();
    const apiItems = Array.isArray(data) ? data : (data.items || data.contacts || []);
    if (apiItems.length) renderAdminContacts(apiItems);
  } catch (_) {}
}
window.loadAdminContacts = loadAdminContacts;

async function refreshAll(speakNew = false) {
  await Promise.all([refreshUnits(), refreshIncidents(speakNew), loadNotifications(), loadFeedback(), loadAdminContacts()]);
}

document.addEventListener("click", (e) => {
  if (e.target.closest('[data-section="sec-reports"]')) {
    setTimeout(() => { loadAdminContacts(); loadFeedback(); }, 50);
  }
});

document.addEventListener("DOMContentLoaded", async () => {
  restoreDemoStorage();
  loadAdminContacts();
  window.RescueDeskVoice?.initVoiceAgent();
  await loadMeta();
  await refreshAll(false);
  setInterval(loadNotifications, 15000);
});