const form = document.getElementById("referral-form");
const memberSelect = document.getElementById("to_user_id");
const submitBtn = document.getElementById("referral-btn");

function renderProfile(user) {
  const status = document.getElementById("profile-card");
  status.innerHTML = `
    ${avatarHtml(user)}
    <h1>${esc(user.name)}</h1>
    <p class="profession">${esc(user.profession) || "Member"}</p>
    <span class="member-badge">${esc(user.member_number)}</span>
    <div id="attendance-pill"></div>
  `;
}

function renderAttendance(attendance) {
  const el = document.getElementById("attendance-pill");
  if (!attendance) {
    el.innerHTML = `<span class="pill none"><span class="dot"></span>No meetings yet</span>`;
    return;
  }
  const meeting = attendance.meeting.name;
  if (attendance.present === null) {
    el.innerHTML = `<span class="pill pending"><span class="dot"></span>Attendance not marked · ${esc(meeting)}</span>`;
  } else if (attendance.present) {
    el.innerHTML = `<span class="pill present"><span class="dot"></span>Present · ${esc(meeting)}</span>`;
  } else {
    el.innerHTML = `<span class="pill absent"><span class="dot"></span>Absent · ${esc(meeting)}</span>`;
  }
}

function renderHistory(referrals) {
  const list = document.getElementById("history-list");
  if (!referrals.length) {
    list.innerHTML = `<div class="empty">No referrals yet — give your first one above. 👆</div>`;
    return;
  }
  list.innerHTML = referrals
    .map((ref) => {
      const out = ref.from_user.member_number === currentUser.member_number;
      const peer = out ? ref.to_user : ref.from_user;
      const arrow = out ? "→" : "←";
      const received = !out;
      const open = ref.status !== "closed";
      const statusTag = `<span class="status-tag ${open ? "open" : "closed"}">${open ? "open" : "done"}</span>`;
      const action =
        received && open
          ? `<button class="btn btn-subtle close-ref-btn" data-close-ref="${esc(ref.id)}" type="button">Mark done</button>`
          : "";
      return `
        <div class="history-row">
          ${avatarHtml(peer, "sm")}
          <div class="history-body">
            <div class="history-top">
              <span class="history-dir ${out ? "out" : "in"}">
                <span class="history-arrow">${arrow}</span>
                ${out ? "Given to" : "Received from"}
                <span class="peer">${esc(peer.name)}</span>
              </span>
              ${statusTag}
            </div>
            ${ref.note ? `<p class="history-note">${esc(ref.note)}</p>` : ""}
            <div class="history-meta">${fmtDateTime(ref.created_at)}${ref.meeting ? ` · ${esc(ref.meeting.name)}` : ""} ${action}</div>
          </div>
        </div>`;
    })
    .join("");
}

function renderFollowup(counts) {
  const hint = document.getElementById("followup-hint");
  const open = counts.received_open || 0;
  if (open > 0) {
    hint.textContent = `${open} referral${open === 1 ? "" : "s"} waiting for your follow-up. Don't forget to close them.`;
    hint.classList.remove("hidden");
  } else {
    hint.classList.add("hidden");
  }
}

let currentUser = null;

function reloadDashboard() {
  return api("/api/dashboard").then((data) => {
    document.getElementById("count-given").textContent = data.counts.given;
    document.getElementById("count-received").textContent = data.counts.received;
    renderFollowup(data.counts);
    renderHistory(data.recent_referrals);
    return data;
  });
}

api("/api/dashboard")
  .then((data) => {
    currentUser = data.user;
    renderProfile(data.user);
    renderAttendance(data.attendance);
    document.getElementById("count-given").textContent = data.counts.given;
    document.getElementById("count-received").textContent = data.counts.received;
    renderFollowup(data.counts);
    renderHistory(data.recent_referrals);
    if (data.user.role === "admin") {
      const link = document.getElementById("admin-link");
      link.classList.remove("hidden");
      link.addEventListener("click", () => (location.href = "/admin"));
    }
  })
  .catch(() => {});

document.getElementById("history-list").addEventListener("click", (e) => {
  const btn = e.target.closest("[data-close-ref]");
  if (!btn) return;
  btn.disabled = true;
  btn.textContent = "Closing…";
  api(`/api/referrals/${btn.dataset.closeRef}/close`, { method: "POST" })
    .then((data) => {
      toast(data.detail);
      return reloadDashboard();
    })
    .catch((err) => {
      toast(err.message, "error");
      btn.disabled = false;
      btn.textContent = "Mark done";
    });
});

api("/api/members")
  .then((members) => {
    memberSelect.innerHTML =
      `<option value="" disabled selected>Choose a member…</option>` +
      members
        .map((m) => `<option value="${esc(m.member_number)}">${esc(m.name)} · ${esc(m.member_number)}</option>`)
        .join("");
  })
  .catch(() => {});

form.addEventListener("submit", (event) => {
  event.preventDefault();
  if (!memberSelect.value) {
    toast("Pick a member to refer.", "error");
    return;
  }
  const note = form.note.value.trim();
  if (!note) {
    toast("Describe the referral so the member knows what to do with it.", "error");
    form.note.focus();
    return;
  }
  submitBtn.disabled = true;
  submitBtn.textContent = "Sending…";
  const payload = { to_member_number: memberSelect.value, note };
  api("/api/referrals", { method: "POST", body: payload })
    .then((data) => {
      form.reset();
      toast(data.detail);
      return reloadDashboard();
    })
    .catch((err) => toast(err.message, "error"))
    .finally(() => {
      submitBtn.disabled = false;
      submitBtn.textContent = "Give referral";
    });
});

/* ---------- Referral requests ---------- */

function renderRequests(data) {
  const list = document.getElementById("requests-list");
  if (!data.open_requests.length) {
    list.innerHTML = `<div class="empty">No open requests from other members.</div>`;
  } else {
    list.innerHTML = data.open_requests
      .map(
        (req) => `
        <div class="request-row" data-request-id="${req.id}">
          <div class="history-top">
            <span class="history-dir">${esc(req.user.name)}</span>
            <span class="history-meta">${esc(req.user.profession) || "Member"} · ${fmtDateTime(req.created_at)}</span>
          </div>
          <p class="request-note">${esc(req.note)}</p>
          <div class="request-meta">
            <button class="btn btn-subtle btn-sm req-give" type="button">Give referral</button>
          </div>
          <form class="req-form hidden">
            <textarea placeholder="What you're sending, and any context for the connection…" required></textarea>
            <button class="btn btn-sm" type="submit">Send</button>
          </form>
        </div>`
      )
      .join("");
  }

  const mine = document.getElementById("my-requests-list");
  if (!data.my_requests.length) {
    mine.innerHTML = `<div class="empty">You haven't posted any requests yet.</div>`;
  } else {
    mine.innerHTML = data.my_requests
      .map(
        (req) => `
        <div class="my-request-row">
          <span class="note">${esc(req.note)}</span>
          <span class="tag ${req.status === "fulfilled" ? "ok" : "muted"}">${req.status}</span>
        </div>`
      )
      .join("");
  }
}

document.getElementById("requests-list").addEventListener("click", (e) => {
  const btn = e.target.closest(".req-give");
  if (!btn) return;
  const row = btn.closest(".request-row");
  const formEl = row.querySelector(".req-form");
  const isHidden = formEl.classList.toggle("hidden");
  btn.textContent = isHidden ? "Give referral" : "Cancel";
});

document.getElementById("requests-list").addEventListener("submit", (e) => {
  if (!e.target.classList.contains("req-form")) return;
  e.preventDefault();
  const row = e.target.closest(".request-row");
  const note = e.target.querySelector("textarea").value.trim();
  if (!note) {
    toast("Add a note so they know what you're sending.", "error");
    return;
  }
  const sendBtn = e.target.querySelector("button[type='submit']");
  sendBtn.disabled = true;
  api(`/api/referral-requests/${row.dataset.requestId}/fulfill`, { method: "POST", body: { note } })
    .then((data) => {
      toast(data.detail);
      return reloadDashboard();
    })
    .then(() => api("/api/referral-requests"))
    .then(renderRequests)
    .catch((err) => toast(err.message, "error"));
});

const reqForm = document.getElementById("request-form");
const reqBtn = document.getElementById("request-btn");
reqForm.addEventListener("submit", (event) => {
  event.preventDefault();
  const note = document.getElementById("request-note").value.trim();
  if (!note) {
    toast("Describe what you're looking for.", "error");
    return;
  }
  reqBtn.disabled = true;
  reqBtn.textContent = "Posting…";
  api("/api/referral-requests", { method: "POST", body: { note } })
    .then((data) => {
      reqForm.reset();
      toast(data.detail);
      return api("/api/referral-requests");
    })
    .then(renderRequests)
    .catch((err) => toast(err.message, "error"))
    .finally(() => {
      reqBtn.disabled = false;
      reqBtn.textContent = "Post request";
    });
});

api("/api/referral-requests").then(renderRequests).catch(() => {});

document.getElementById("logout-btn").addEventListener("click", logout);
