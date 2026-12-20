
let currentFilter = "ALL";
let lastSpokenCode = null;
const sevClass = (s) => s.startsWith("P1") ? "b-p1" : (s.startsWith("P2") ? "b-p2" : "b-p3");

async function loadMeta() {
  const meRes = await fetch("/api/v1/auth/me");
  if (meRes.ok) {
    const me = await meRes.json();
    document.getElementById("userLabel").textContent = me.user.full_name;
  }
}

async function decide(id, decision) {
  await fetch(`/api/v1/incidents/${id}/decide`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ decision }),
  });
  await refreshAll();
}

async function releaseUnit(unitName) {
  await fetch(`/api/v1/units/${encodeURIComponent(unitName)}/release`, { method: "POST" });
  await refreshUnits();
}

async function refreshUnits() {
  const res = await fetch("/api/v1/units");
  const data = await res.json();
  const items = data.items || [];
  const avail = items.filter(u => u.status === "AVAILABLE").length;
  document.getElementById("kUnits").textContent = `${avail}/${items.length}`;

  document.getElementById("unitGrid").innerHTML = items.map(u => `
    <div class="unit-item">
      <div>
        <div class="unit-name">${u.unit_name}</div>
        <div class="muted">${u.assigned_code ? `Assigned to ${u.assigned_code}` : "Ready at station"}</div>
      </div>
      <div style="display:flex;align-items:center;gap:6px;">
        <span class="badge ${u.status === "AVAILABLE" ? "b-avail" : "b-busy"}">${u.status}</span>
        ${u.status === "DEPLOYED" ? `<button class="btn btn-outline btn-sm" onclick="releaseUnit('${u.unit_name.replace(/'/g, "\\'")}')">Release</button>` : ""}
      </div>
    </div>
  `).join("");
}

async function refreshIncidents(speakNew = false) {
  const res = await fetch(`/api/v1/incidents?status=${currentFilter}`);
  const data = await res.json();
  const items = data.items || [];

  document.getElementById("kPending").textContent = data.pending_count;
  document.getElementById("kDispatched").textContent = data.dispatched_count;
  document.getElementById("kRejected").textContent = data.rejected_count;

  const pill = document.getElementById("pendingPill");
  pill.textContent = `${data.pending_count} Pending`;
  pill.className = data.pending_count > 0 ? "notif-pill" : "notif-pill clear";

  // Always fetch pending queue for the approval box
  const pRes = await fetch("/api/v1/incidents?status=PENDING_APPROVAL");
  const pData = await pRes.json();
  const pending = pData.items || [];

  const q = document.getElementById("approvalQueue");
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
          ${item.agent_trace.map(s => `<div class="step"><strong>${s.agent}</strong>${s.summary}</div>`).join("")}
        </div>
        <div class="approval-actions">
          <button class="btn btn-teal btn-sm" onclick="decide(${item.id}, 'DISPATCH')">Yes, Dispatch ${item.recommended_unit}</button>
          <button class="btn btn-danger btn-sm" onclick="decide(${item.id}, 'REJECT')">No, Reject Report</button>
          <button class="btn btn-outline btn-sm" onclick="window.RescueDeskVoice?.speakText('${item.approval_prompt.replace(/'/g, "\\'")}')">Replay Audio</button>
        </div>
      </div>
    `).join("");
  }

  const h = document.getElementById("historyBody");
  if (!items.length) {
    h.innerHTML = `<tr><td colspan="7" class="muted">No matching records.</td></tr>`;
  } else {
    h.innerHTML = items.map(x => `
      <tr>
        <td><strong>${x.code}</strong></td>
        <td>${x.zone}</td>
        <td>${x.hazard_type}</td>
        <td>${x.authenticity_pct}%</td>
        <td><span class="badge ${sevClass(x.severity)}">${x.severity}</span></td>
        <td>${x.recommended_unit}</td>
        <td><strong>${x.status.replace("_", " ")}</strong></td>
      </tr>
    `).join("");
  }
}

async function refreshAll(speakNew = false) {
  await Promise.all([refreshUnits(), refreshIncidents(speakNew)]);
}

document.querySelectorAll(".chip").forEach(chip => {
  chip.addEventListener("click", () => {
    document.querySelectorAll(".chip").forEach(c => c.classList.remove("active"));
    chip.classList.add("active");
    currentFilter = chip.dataset.filter;
    refreshIncidents(false);
  });
});

document.getElementById("incidentForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const btn = document.getElementById("submitBtn");
  const dup = document.getElementById("dupAlert");
  dup.style.display = "none";
  btn.disabled = true;
  btn.textContent = "Agents Analyzing...";
  const fd = new FormData(e.target);
  try {
    const res = await fetch("/api/v1/incidents", { method: "POST", body: fd });
    const data = await res.json();
    if (data.duplicate) {
      dup.textContent = data.message;
      dup.style.display = "block";
    } else {
      await refreshAll(true);
    }
  } finally {
    btn.disabled = false;
    btn.textContent = "Run AI Agents & Notify Operator";
  }
});

document.getElementById("logoutBtn").addEventListener("click", async () => {
  await fetch("/api/v1/auth/logout", { method: "POST" });
  window.location.href = "/login";
});

(async () => {
  window.RescueDeskVoice?.initVoiceAgent();
  await loadMeta();
  await refreshAll(false);
})();
function applySearchFilter() {
  const q = (document.getElementById("dashboard-search")?.value || "").trim().toLowerCase();
  if (!q) {
    if (typeof renderTableAndMap === "function" && Array.isArray(window.lastIncidents)) {
      renderTableAndMap(window.lastIncidents);
    }
    return;
  }
  const source = Array.isArray(window.lastIncidents) ? window.lastIncidents : [];
  const filtered = source.filter(i =>
    [
      i.id,
      i.code,
      i.hazard,
      i.hazard_type,
      i.location,
      i.zone,
      i.city,
      i.status,
      i.unit,
      i.recommended_unit
    ].some(v => String(v || "").toLowerCase().includes(q))
  );
  if (typeof renderTableAndMap === "function") {
    renderTableAndMap(filtered);
  }
}

async function loadNotifications() {
  try {
    const res = await fetch("/api/v1/notifications");
    if (!res.ok) return;
    const data = await res.json();
    const countEl = document.getElementById("notif-count");
    if (countEl) countEl.innerText = data.unread_count ?? 0;

    const list = document.getElementById("notif-list");
    if (!list) return;
    if (!data.items || !data.items.length) {
      list.innerHTML = `<div style="color:var(--muted);">No notifications yet.</div>`;
      return;
    }
    list.innerHTML = data.items.map(n => `
      <div class="agent-step" style="border-left-color:${n.is_read ? "#cbd5e1" : "var(--red)"};">
        <b>${n.title}</b> (${n.severity}) — <span style="color:var(--muted);">${n.created_at}</span><br>
        ${n.message}
      </div>
    `).join("");
  } catch (_) {}
}

function toggleNotifications() {
  const p = document.getElementById("notif-panel");
  if (!p) return;
  p.style.display = p.style.display === "none" ? "block" : "none";
  if (p.style.display === "block") loadNotifications();
}

async function markAllNotifsRead() {
  await fetch("/api/v1/notifications/read-all", { method: "POST" }).catch(() => {});
  loadNotifications();
}

async function loadFeedback() {
  try {
    const res = await fetch("/api/v1/feedback");
    if (!res.ok) return;
    const data = await res.json();
    const statsEl = document.getElementById("fb-stats");
    if (statsEl) {
      statsEl.innerText = `Avg: ${data.avg_rating}/5 • On-Time: ${data.on_time_pct}%`;
    }
    const box = document.getElementById("fb-list");
    if (!box) return;
    box.innerHTML = (data.items || []).slice(0, 5).map(f => `
      <div class="agent-step">
        <b>#${f.incident_id || "General"}</b> — ⭐ ${f.rating}/5 (${f.on_time ? "Timely" : "Delayed"})<br>
        ${f.comment || "No comment"}
      </div>
    `).join("");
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

async function loadAdminContacts() {
  try {
    const res = await fetch("/api/v1/admin/contacts");
    if (!res.ok) return;
    const data = await res.json();
    const el = document.getElementById("admin-contacts-list");
    if (!el) return;
    el.innerHTML = (data.items || []).map(c => `
      <div class="agent-step">
        <b>${c.name}</b> — <span style="color:var(--teal); font-weight:700;">${c.phone}</span><br>
        Shift: ${c.shift} • Channel: ${c.channel}
      </div>
    `).join("");
  } catch (_) {}
}

document.addEventListener("DOMContentLoaded", () => {
  loadNotifications();
  loadFeedback();
  loadAdminContacts();
  setInterval(loadNotifications, 15000);
});