let currentFilter = "ALL";
let lastSpokenCode = null;
window.lastIncidents = [];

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
  try {
    await fetch(`/api/v1/incidents/${encodeURIComponent(id)}/decide`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ decision })
    });
  } catch (_) {}
  await refreshAll();
}

async function releaseUnit(unitName) {
  try {
    await fetch(`/api/v1/units/${encodeURIComponent(unitName)}/release`, { method: "POST" });
  } catch (_) {}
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
        <div>
          <div class="unit-name">${u.unit_name}</div>
          <div class="muted">${u.assigned_code ? `Assigned to ${u.assigned_code}` : "Ready at station"}</div>
        </div>
        <div style="display:flex;align-items:center;gap:6px;">
          <span class="badge ${u.status === "AVAILABLE" ? "b-avail" : "b-busy"}">${u.status}</span>
          ${u.status === "DEPLOYED"
            ? `<button class="btn btn-outline btn-sm" onclick="releaseUnit('${String(u.unit_name).replace(/'/g, "\\'")}')">Release</button>`
            : ""}
        </div>
      </div>
    `).join("");
  } catch (_) {}
}

async function refreshIncidents(speakNew = false) {
  try {
    const res = await fetch(`/api/v1/incidents?status=${encodeURIComponent(currentFilter)}`, { cache: "no-store" });
    if (!res.ok) return;
    const data = await res.json();
    const items = data.items || [];
    window.lastIncidents = items;

    setText("kPending", data.pending_count ?? 0);
    setText("kDispatched", data.dispatched_count ?? 0);
    setText("kRejected", data.rejected_count ?? 0);

    const pill = document.getElementById("pendingPill");
    if (pill) {
      const pCount = data.pending_count ?? 0;
      pill.textContent = `${pCount} Pending`;
      pill.className = pCount > 0 ? "notif-pill" : "notif-pill clear";
    }

    const q = document.getElementById("approvalQueue");
    if (q) {
      const pRes = await fetch("/api/v1/incidents?status=PENDING_APPROVAL", { cache: "no-store" });
      const pData = pRes.ok ? await pRes.json() : { items: [] };
      const pending = pData.items || [];

      if (!pending.length) {
        q.innerHTML = `<p class="muted">All clear. No pending incidents awaiting operator approval.</p>`;
      } else {
        if (speakNew && pending[0].code !== lastSpokenCode) {
          lastSpokenCode = pending[0].code;
          window.RescueDeskVoice?.speakText(pending[0].approval_prompt);
        }
        q.innerHTML = pending.map(item => `
          <div class="approval-card ${item.is_authentic ? "" : "flagged"}">
            <div class="approval-top">
              <div>
                <strong>${item.code}</strong> · ${item.zone} · <span class="muted">${item.source}</span><br/>
                <span class="badge ${sevClass(item.severity)}">${item.severity}</span>
                <span class="badge ${item.is_authentic ? "b-auth" : "b-flag"}">${item.is_authentic ? "Verified" : "Low Authenticity"} (${item.authenticity_pct}%)</span>
              </div>
              ${item.image_url ? `<img src="${item.image_url}" class="thumb" alt="evidence" />` : ""}
            </div>
            <div class="approval-prompt">${item.approval_prompt}</div>
            <div class="agent-steps">
              ${(item.agent_trace || []).map(s => `<div class="step"><strong>${s.agent}</strong>${s.summary}</div>`).join("")}
            </div>
            <div class="approval-actions">
              <button class="btn btn-teal btn-sm" onclick="decide(${item.id}, 'DISPATCH')">Yes, Dispatch ${item.recommended_unit}</button>
              <button class="btn btn-danger btn-sm" onclick="decide(${item.id}, 'REJECT')">No, Reject Report</button>
              <button class="btn btn-outline btn-sm" onclick="window.RescueDeskVoice?.speakText('${String(item.approval_prompt || "").replace(/'/g, "\\'")}')">Replay Audio</button>
            </div>
          </div>
        `).join("");
      }
    }

    applySearchFilter();
  } catch (_) {}
}

function applySearchFilter() {
  const q = (document.getElementById("dashboard-search")?.value || "").trim().toLowerCase();
  const source = Array.isArray(window.lastIncidents) ? window.lastIncidents : [];
  const filtered = !q
    ? source
    : source.filter(i =>
        [
          i.id, i.code, i.hazard, i.hazard_type, i.location,
          i.zone, i.city, i.status, i.unit, i.recommended_unit
        ].some(v => String(v || "").toLowerCase().includes(q))
      );

  renderHistoryRows(filtered);
  if (typeof renderTableAndMap === "function") {
    renderTableAndMap(filtered);
  }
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
    if (!items.length) {
      list.innerHTML = `<div style="color:var(--muted);">No new alerts yet. Submit an emergency to trigger an alert.</div>`;
      return;
    }
    list.innerHTML = items.map(n => `
      <div class="agent-step" style="border-left-color:${n.is_read ? "#cbd5e1" : "var(--red,#dc2626)"};">
        <b>${n.title}</b> (${n.severity}) — <span style="color:var(--muted);">${n.created_at}</span><br>
        ${n.message}
      </div>
    `).join("");
  } catch (_) {
    if (list) list.innerHTML = `<div style="color:var(--muted);">No alerts loaded right now.</div>`;
  }
}

function toggleNotifications() {
  const p = document.getElementById("notif-panel");
  if (!p) return;
  const isHidden = window.getComputedStyle(p).display === "none";
  p.style.display = isHidden ? "block" : "none";
  if (isHidden) {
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
      ? items.slice(0, 5).map(f => `
          <div class="agent-step">
            <b>#${f.incident_id || "General"}</b> — ⭐ ${f.rating}/5 (${f.on_time ? "Timely" : "Delayed"})<br>
            ${f.comment || "No comment"}
          </div>
        `).join("")
      : `<div class="muted">No feedback submitted yet.</div>`;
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
    if (typeof showToast === "function") showToast("Feedback saved!");
    const commentEl = document.getElementById("fb-comment");
    if (commentEl) commentEl.value = "";
    loadFeedback();
  } else if (typeof showToast === "function") {
    showToast("Could not save feedback");
  }
}

function renderAdminContacts(items) {
  const el = document.getElementById("admin-contacts-list");
  if (!el) return;
  const rows = Array.isArray(items) && items.length ? items : FALLBACK_CONTACTS;
  el.innerHTML = rows.map(c => `
    <div class="agent-step">
      <b>${c.name || "Duty Officer"}</b> — <span style="color:var(--teal,#0d9488);font-weight:700;">${c.phone || "1122"}</span><br>
      Shift: ${c.shift || "24/7"} • Channel: ${c.channel || "Phone"}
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
  await Promise.all([
    refreshUnits(),
    refreshIncidents(speakNew),
    loadNotifications(),
    loadFeedback(),
    loadAdminContacts()
  ]);
}

document.querySelectorAll(".chip").forEach(chip => {
  chip.addEventListener("click", () => {
    document.querySelectorAll(".chip").forEach(c => c.classList.remove("active"));
    chip.classList.add("active");
    currentFilter = chip.dataset.filter;
    refreshIncidents(false);
  });
});

document.getElementById("incidentForm")?.addEventListener("submit", async (e) => {
  e.preventDefault();
  const btn = document.getElementById("submitBtn");
  const dup = document.getElementById("dupAlert");
  if (dup) dup.style.display = "none";
  if (btn) {
    btn.disabled = true;
    btn.textContent = "Agents Analyzing...";
  }
  const fd = new FormData(e.target);
  try {
    const res = await fetch("/api/v1/incidents", { method: "POST", body: fd });
    const data = await res.json();
    if (data.duplicate && dup) {
      dup.textContent = data.message;
      dup.style.display = "block";
    } else {
      await refreshAll(true);
    }
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.textContent = "Run AI Agents & Notify Operator";
    }
  }
});

document.getElementById("logoutBtn")?.addEventListener("click", async () => {
  await fetch("/api/v1/auth/logout", { method: "POST" }).catch(() => {});
  window.location.href = "/login";
});

document.addEventListener("click", (e) => {
  if (e.target.closest('[data-section="sec-reports"]')) {
    setTimeout(() => {
      loadAdminContacts();
      loadFeedback();
    }, 50);
  }
});

document.addEventListener("DOMContentLoaded", async () => {
  loadAdminContacts();
  window.RescueDeskVoice?.initVoiceAgent();
  await loadMeta();
  await refreshAll(false);
  setInterval(loadNotifications, 15000);
});