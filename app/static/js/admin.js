/* Admin console: tabs, members CRUD, meetings + attendance, referrals, stats. */

const state = {
  members: [],
  meetings: [],
  currentAttendanceMeeting: null,
};

/* ---------- Guard ---------- */

if (!getToken()) {
  location.replace("/login");
}

api("/api/auth/me").catch(() => {});

/* ---------- Tabs ---------- */

document.querySelectorAll(".tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((t) => t.classList.remove("active"));
    document.querySelectorAll(".tab-panel").forEach((p) => p.classList.add("hidden"));
    tab.classList.add("active");
    document.getElementById(`tab-${tab.dataset.tab}`).classList.remove("hidden");
    if (tab.dataset.tab === "overview") loadOverview();
    if (tab.dataset.tab === "members") loadMembers();
    if (tab.dataset.tab === "meetings") loadMeetings();
    if (tab.dataset.tab === "referrals") loadReferrals();
    if (tab.dataset.tab === "requests") loadRequests();
    if (tab.dataset.tab === "tracking") loadTracking();
  });
});

/* ---------- Modal helpers ---------- */

function openModal(id) {
  document.getElementById(id).classList.add("open");
}

function closeModal(id) {
  document.getElementById(id).classList.remove("open");
}

document.querySelectorAll("[data-close]").forEach((btn) => {
  btn.addEventListener("click", () => closeModal(btn.dataset.close));
});

document.querySelectorAll(".modal-overlay").forEach((overlay) => {
  overlay.addEventListener("click", (e) => {
    if (e.target === overlay) overlay.classList.remove("open");
  });
});

function confirmDialog(message) {
  return window.confirm(message);
}

/* ---------- Overview ---------- */

function loadOverview() {
  api("/api/admin/stats")
    .then((stats) => {
      document.getElementById("st-members").textContent = stats.total_members;
      document.getElementById("st-meetings").textContent = stats.total_meetings;
      document.getElementById("st-referrals").textContent = stats.total_referrals;

      const att = document.getElementById("st-attendance");
      if (!stats.latest_attendance) {
        att.innerHTML = `<div class="empty">No meetings yet — create one to start tracking attendance.</div>`;
      } else {
        const a = stats.latest_attendance;
        const pct = a.total ? Math.round((a.present / a.total) * 100) : 0;
        att.innerHTML = `
          <div class="history-row" style="border-bottom: none">
            <div class="history-body">
              <div class="history-top">
                <span class="history-dir">${esc(a.meeting.name)}</span>
                <span class="history-meta">${fmtDate(a.meeting.date)}</span>
              </div>
              <p class="history-note">${a.present} of ${a.total} members present (${pct}%)</p>
            </div>
          </div>`;
      }

      const givers = document.getElementById("st-givers");
      if (!stats.top_givers.length) {
        givers.innerHTML = `<div class="empty">No referrals given yet.</div>`;
      } else {
        const max = stats.top_givers[0].count;
        givers.innerHTML = stats.top_givers
          .map((g) => {
            const pct = max ? (g.count / max) * 100 : 0;
            return `
            <div class="history-row">
              <div class="history-body">
                <div class="history-top">
                  <span class="history-dir">${esc(g.name)}</span>
                  <span class="history-meta">${g.count} given</span>
                </div>
                <div class="bar" style="margin-top:8px"><div style="width:${pct}%"></div></div>
              </div>
            </div>`;
          })
          .join("");
      }

      api("/api/admin/analytics")
        .then((a) => {
          document.getElementById("st-activity").innerHTML = `
            <div class="kv"><span class="k">Total sign-ins</span><span class="v">${a.total_logins}</span></div>
            <div class="kv"><span class="k">Members who signed in</span><span class="v">${a.unique_logins}</span></div>
            <div class="kv"><span class="k">Sign-ins in the last ${a.days} days</span><span class="v">${a.logins_last_7_days}</span></div>
            <div class="kv"><span class="k">Failed sign-in attempts</span><span class="v">${a.failed_logins}</span></div>
            <div class="kv"><span class="k">Active members (${a.days} days)</span><span class="v">${a.active_members_7d}</span></div>
            <div class="kv"><span class="k">Current sessions</span><span class="v">${a.sessions_active}</span></div>`;
        })
        .catch(() => {});
    })
    .catch((err) => toast(err.message, "error"));
}

/* ---------- Members ---------- */

function loadMembers() {
  api("/api/admin/members")
    .then((members) => {
      state.members = members;
      const wrap = document.getElementById("members-table");
      if (!members.length) {
        wrap.innerHTML = `<div class="empty">No members yet — add your first member.</div>`;
        return;
      }
      wrap.innerHTML = `
        <table>
          <thead><tr><th>Member</th><th>Profession</th><th>Member #</th><th>Role</th><th></th></tr></thead>
          <tbody>
            ${members
              .map(
                (m) => `
              <tr>
                <td><div class="cell-user">${avatarHtml(m, "sm")}<span class="name">${esc(m.name)}</span></div></td>
                <td class="muted">${esc(m.profession) || "—"}</td>
                <td class="muted">${esc(m.member_number)}</td>
                <td><span class="tag ${m.role === "admin" ? "ok" : "muted"}">${m.role}</span></td>
                <td><div class="actions">
                  <button class="icon-btn" data-edit-member="${m.id}" title="Edit">✎</button>
                  ${m.role !== "admin" ? `<button class="icon-btn danger" data-del-member="${m.id}" title="Delete">✕</button>` : ""}
                </div></td>
              </tr>`
              )
              .join("")}
          </tbody>
        </table>`;

      wrap.querySelectorAll("[data-edit-member]").forEach((btn) =>
        btn.addEventListener("click", () => editMember(btn.dataset.editMember))
      );
      wrap.querySelectorAll("[data-del-member]").forEach((btn) =>
        btn.addEventListener("click", () => deleteMember(btn.dataset.delMember))
      );
    })
    .catch((err) => toast(err.message, "error"));
}

function openMemberModal(member) {
  document.getElementById("member-modal-title").textContent = member ? "Edit member" : "Add member";
  document.getElementById("mf-id").value = member ? member.id : "";
  document.getElementById("mf-name").value = member ? member.name : "";
  document.getElementById("mf-number").value = member ? member.member_number : "";
  document.getElementById("mf-profession").value = member ? member.profession : "";
  document.getElementById("mf-password").value = "";
  document.getElementById("mf-photo").value = "";
  openModal("member-modal");
}

function editMember(id) {
  const member = state.members.find((m) => m.id === id);
  if (member) openMemberModal(member);
}

function deleteMember(id) {
  const member = state.members.find((m) => m.id === id);
  if (!member) return;
  if (!confirmDialog(`Delete ${member.name}? Their referrals are removed too.`)) return;
  api(`/api/admin/members/${id}`, { method: "DELETE" })
    .then((data) => {
      toast(data.detail);
      loadMembers();
      loadOverview();
    })
    .catch((err) => toast(err.message, "error"));
}

document.getElementById("add-member-btn").addEventListener("click", () => openMemberModal(null));

document.getElementById("member-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const id = document.getElementById("mf-id").value;
  const formData = new FormData();
  formData.append("name", document.getElementById("mf-name").value.trim());
  formData.append("member_number", document.getElementById("mf-number").value.trim());
  formData.append("profession", document.getElementById("mf-profession").value.trim());
  const password = document.getElementById("mf-password").value;
  if (password) formData.append("password", password);
  const photo = document.getElementById("mf-photo").files[0];
  if (photo) formData.append("profile_photo", photo);

  const isEdit = Boolean(id);
  const url = isEdit ? `/api/admin/members/${id}` : "/api/admin/members";
  const method = isEdit ? "PATCH" : "POST";

  api(url, { method, body: formData })
    .then((data) => {
      closeModal("member-modal");
      toast(data.detail);
      loadMembers();
      loadOverview();
    })
    .catch((err) => toast(err.message, "error"));
});

/* ---------- Meetings ---------- */

function loadMeetings() {
  api("/api/admin/meetings")
    .then((meetings) => {
      state.meetings = meetings;
      const wrap = document.getElementById("meetings-table");
      if (!meetings.length) {
        wrap.innerHTML = `<div class="empty">No meetings yet — create your first one.</div>`;
        return;
      }
      wrap.innerHTML = `
        <table>
          <thead><tr><th>Name</th><th>Date</th><th></th></tr></thead>
          <tbody>
            ${meetings
              .map(
                (m) => `
              <tr>
                <td><span class="name">${esc(m.name)}</span></td>
                <td class="muted">${fmtDate(m.date)}</td>
                <td><div class="actions">
                  <button class="btn btn-subtle btn-sm" data-attend-meeting="${m.id}">Attendance</button>
                  <button class="icon-btn" data-edit-meeting="${m.id}" title="Edit">✎</button>
                  <button class="icon-btn danger" data-del-meeting="${m.id}" title="Delete">✕</button>
                </div></td>
              </tr>`
              )
              .join("")}
          </tbody>
        </table>`;

      wrap.querySelectorAll("[data-attend-meeting]").forEach((btn) =>
        btn.addEventListener("click", () => openAttendance(btn.dataset.attendMeeting))
      );
      wrap.querySelectorAll("[data-edit-meeting]").forEach((btn) =>
        btn.addEventListener("click", () => editMeeting(btn.dataset.editMeeting))
      );
      wrap.querySelectorAll("[data-del-meeting]").forEach((btn) =>
        btn.addEventListener("click", () => deleteMeeting(btn.dataset.delMeeting))
      );
    })
    .catch((err) => toast(err.message, "error"));
}

function openMeetingModal(meeting) {
  document.getElementById("meeting-modal-title").textContent = meeting ? "Edit meeting" : "New meeting";
  document.getElementById("mt-id").value = meeting ? meeting.id : "";
  document.getElementById("mt-name").value = meeting ? meeting.name : "";
  document.getElementById("mt-date").value = meeting ? meeting.date : new Date().toISOString().slice(0, 10);
  openModal("meeting-modal");
}

function editMeeting(id) {
  const meeting = state.meetings.find((m) => m.id === id);
  if (meeting) openMeetingModal(meeting);
}

function deleteMeeting(id) {
  const meeting = state.meetings.find((m) => m.id === id);
  if (!meeting) return;
  if (!confirmDialog(`Delete meeting "${meeting.name}"? Attendance is removed too.`)) return;
  api(`/api/admin/meetings/${id}`, { method: "DELETE" })
    .then((data) => {
      toast(data.detail);
      loadMeetings();
      loadOverview();
    })
    .catch((err) => toast(err.message, "error"));
}

document.getElementById("add-meeting-btn").addEventListener("click", () => openMeetingModal(null));

document.getElementById("meeting-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const id = document.getElementById("mt-id").value;
  const payload = {
    name: document.getElementById("mt-name").value.trim(),
    date: document.getElementById("mt-date").value,
  };
  const url = id ? `/api/admin/meetings/${id}` : "/api/admin/meetings";
  const method = id ? "PATCH" : "POST";
  api(url, { method, body: payload })
    .then((data) => {
      closeModal("meeting-modal");
      toast(data.detail);
      loadMeetings();
      loadOverview();
    })
    .catch((err) => toast(err.message, "error"));
});

/* ---------- Attendance ---------- */

function openAttendance(meetingId) {
  const meeting = state.meetings.find((m) => m.id === meetingId);
  if (!meeting) return;
  state.currentAttendanceMeeting = meeting;
  document.getElementById("attendance-title").textContent = `Mark attendance · ${meeting.name}`;
  const list = document.getElementById("attendance-list");
  list.innerHTML = `<div class="empty">Loading members…</div>`;
  openModal("attendance-modal");

  api(`/api/admin/meetings/${meetingId}/attendance`)
    .then((data) => {
      list.innerHTML = data.rows
        .map((row) => {
          const checked = row.present === true;
          const undecided = row.present === null;
          return `
          <div class="attend-row">
            <div class="cell-user">
              ${avatarHtml(row.member, "sm")}
              <div>
                <div class="name">${esc(row.member.name)}</div>
                <div class="sub">${esc(row.member.member_number)}${undecided ? " · not marked" : ""}</div>
              </div>
            </div>
            <label class="switch" title="Present">
              <input type="checkbox" data-member="${esc(row.member.member_number)}" ${checked ? "checked" : ""}>
              <span class="track"></span>
            </label>
          </div>`;
        })
        .join("");
    })
    .catch((err) => {
      list.innerHTML = `<div class="empty">${esc(err.message)}</div>`;
    });
}

document.getElementById("attendance-save").addEventListener("click", () => {
  const meeting = state.currentAttendanceMeeting;
  if (!meeting) return;
  const entries = [...document.querySelectorAll("#attendance-list input[data-member]")].map((box) => ({
    member_number: box.dataset.member,
    present: box.checked,
  }));
  api(`/api/admin/meetings/${meeting.id}/attendance`, { method: "POST", body: entries })
    .then((data) => {
      closeModal("attendance-modal");
      toast(data.detail);
      loadOverview();
    })
    .catch((err) => toast(err.message, "error"));
});

/* ---------- Referrals ---------- */

function loadReferrals() {
  api("/api/admin/referrals")
    .then((referrals) => {
      const wrap = document.getElementById("referrals-table");
      if (!referrals.length) {
        wrap.innerHTML = `<div class="empty">No referrals yet.</div>`;
        return;
      }
      wrap.innerHTML = `
        <table>
          <thead><tr><th>From</th><th>To</th><th>Note</th><th>Status</th><th>When</th></tr></thead>
          <tbody>
            ${referrals
              .map(
                (r) => `
              <tr>
                <td><div class="cell-user">${avatarHtml(r.from_user, "sm")}<span class="name">${esc(r.from_user.name)}</span></div></td>
                <td><div class="cell-user">${avatarHtml(r.to_user, "sm")}<span class="name">${esc(r.to_user.name)}</span></div></td>
                <td class="muted" style="max-width:320px">${esc(r.note) || "—"}</td>
                <td><span class="status-tag ${esc(r.status) === "closed" ? "closed" : "open"}">${esc(r.status)}</span></td>
                <td class="faint">${fmtDateTime(r.created_at)}</td>
              </tr>`
              )
              .join("")}
          </tbody>
        </table>`;
    })
    .catch((err) => toast(err.message, "error"));
}

/* ---------- Requests ---------- */

function loadRequests() {
  api("/api/admin/requests")
    .then((requests) => {
      const wrap = document.getElementById("requests-table");
      if (!requests.length) {
        wrap.innerHTML = `<div class="empty">No referral requests yet.</div>`;
        return;
      }
      wrap.innerHTML = `
        <table>
          <thead><tr><th>Member</th><th>Note</th><th>Status</th><th>When</th></tr></thead>
          <tbody>
            ${requests
              .map(
                (r) => `
              <tr>
                <td><div class="cell-user">${avatarHtml(r.user, "sm")}<span class="name">${esc(r.user.name)}</span></div></td>
                <td class="muted">${esc(r.note)}</td>
                <td><span class="tag ${r.status === "fulfilled" ? "ok" : "muted"}">${esc(r.status)}</span></td>
                <td class="faint">${fmtDateTime(r.created_at)}</td>
              </tr>`
              )
              .join("")}
          </tbody>
        </table>`;
    })
    .catch((err) => toast(err.message, "error"));
}

/* ---------- Tracking / analytics ---------- */

function barRows(items, max) {
  if (!items || !items.length) return `<div class="empty">No data yet.</div>`;
  return items
    .map((item) => {
      const pct = max ? (item.count / max) * 100 : 0;
      return `
      <div class="bar-row">
        <div class="bar-label"><span>${esc(item.value) || "unknown"}</span><span class="count">${item.count}</span></div>
        <div class="bar"><div style="width:${pct}%"></div></div>
      </div>`;
    })
    .join("");
}

function loadTracking() {
  api("/api/admin/analytics")
    .then((a) => {
      const logins = document.getElementById("tracking-logins");
      const byMember = a.logins_by_member || [];
      logins.innerHTML = `
        <div class="kv"><span class="k">Total sign-ins</span><span class="v">${a.total_logins}</span></div>
        <div class="kv"><span class="k">Members who signed in</span><span class="v">${a.unique_logins}</span></div>
        <div class="kv"><span class="k">Sign-ins, last ${a.days} days</span><span class="v">${a.logins_last_7_days}</span></div>
        <div class="kv"><span class="k">Active members (${a.days} days)</span><span class="v">${a.active_members_7d}</span></div>
        <div class="kv"><span class="k">Current sessions</span><span class="v">${a.sessions_active}</span></div>
        <h3 style="margin-top:16px">Sign-ins by day</h3>
        ${barRows(a.logins_by_day, Math.max(...(a.logins_by_day || []).map((d) => d.count), 1))}
        <h3 style="margin-top:16px">Sign-ins by member</h3>
        ${barRows(byMember, Math.max(...byMember.map((m) => m.count), 1))}`;

      const places = document.getElementById("tracking-places");
      places.innerHTML = `
        <h3>Countries</h3>${barRows(a.countries, a.countries.length ? a.countries[0].count : 1)}
        <h3 style="margin-top:16px">Cities</h3>${barRows(a.cities, a.cities.length ? a.cities[0].count : 1)}
        <h3 style="margin-top:16px">Internet providers</h3>${barRows(a.isps, a.isps.length ? a.isps[0].count : 1)}`;

      const devices = document.getElementById("tracking-devices");
      devices.innerHTML = `
        <div class="stat-grid">
          <div><h3>Device</h3>${barRows(a.devices, a.devices.length ? a.devices[0].count : 1)}</div>
          <div><h3>Operating system</h3>${barRows(a.os, a.os.length ? a.os[0].count : 1)}</div>
          <div><h3>Browser</h3>${barRows(a.browsers, a.browsers.length ? a.browsers[0].count : 1)}</div>
        </div>`;

      const latest = document.getElementById("tracking-activity");
      const lat = a.latest_logins || [];
      latest.innerHTML = lat.length
        ? `<table class="mini-table">
             <thead><tr><th>Member</th><th>From</th><th>Device</th><th>When</th></tr></thead>
             <tbody>
               ${lat
                 .map(
                   (l) => `
                 <tr>
                   <td><span class="name">${esc(l.name)}</span></td>
                   <td class="muted">${esc(l.city || "—")}${l.country ? ", " + esc(l.country) : ""}<br>
                       <span class="faint">${esc(l.isp || "")}</span></td>
                   <td class="muted">${esc(l.browser)} on ${esc(l.os)} (${esc(l.device)})<br>
                       <span class="faint">${esc(l.screen_size || "")} · ${esc(l.timezone || "")}</span></td>
                   <td class="faint">${fmtDateTime(l.created_at)}</td>
                 </tr>`
                 )
                 .join("")}
             </tbody>
           </table>`
        : `<div class="empty">No sign-ins yet.</div>`;

      return api("/api/admin/sessions");
    })
    .then((sessions) => {
      const el = document.getElementById("tracking-sessions");
      el.innerHTML = sessions.length
        ? `<table class="mini-table">
             <thead><tr><th>Member</th><th>Token</th><th>Signed in</th><th>Expires</th></tr></thead>
             <tbody>
               ${sessions
                 .map(
                   (s) => `
                 <tr>
                   <td><span class="name">${esc(s.name)}</span> <span class="faint">${esc(s.member_number)}</span></td>
                   <td class="muted">${esc(s.token)}</td>
                   <td class="faint">${fmtDateTime(s.created_at)}</td>
                   <td class="faint">${fmtDateTime(s.expires_at)}</td>
                 </tr>`
                 )
                 .join("")}
             </tbody>
           </table>`
        : `<div class="empty">No active sessions.</div>`;
    })
    .catch((err) => toast(err.message, "error"));
}

document.getElementById("logout-btn").addEventListener("click", logout);

loadOverview();
