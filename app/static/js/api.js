/* Shared helpers: token storage, fetch wrapper, toasts, avatars, device info. */

const TOKEN_KEY = "bni_token";

function getToken() {
  return localStorage.getItem(TOKEN_KEY) || "";
}

function setToken(token) {
  localStorage.setItem(TOKEN_KEY, token);
}

function clearToken() {
  localStorage.removeItem(TOKEN_KEY);
}

/* Device/screen/timezone/language volunteered to the tracking layer. */
const CLIENT_INFO = (() => {
  try {
    return {
      "X-Client-Screen": `${screen.width}x${screen.height}`,
      "X-Client-Timezone": Intl.DateTimeFormat().resolvedOptions().timeZone || "",
      "X-Client-Language": (navigator.language || "") + " " + (navigator.languages || []).join(", "),
    };
  } catch {
    return {};
  }
})();

function api(path, options = {}) {
  const opts = options || {};
  const headers = { ...CLIENT_INFO, ...(opts.headers || {}) };
  if (getToken()) headers["Authorization"] = `Bearer ${getToken()}`;

  let body = opts.body;
  if (body && typeof body === "object" && !(body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(body);
  }

  return fetch(path, { method: opts.method || "GET", headers, body })
    .then(async (res) => {
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        const err = new Error(data.detail || "Something went wrong. Please try again.");
        err.status = res.status;
        err.code = data.code;
        throw err;
      }
      return data;
    })
    .catch((err) => {
      if (err.status === 401) {
        clearToken();
        if (!location.pathname.endsWith("/login")) {
          location.href = "/login";
        }
      }
      throw err;
    });
}

function toast(message, type = "success") {
  const root = document.getElementById("toast-root");
  const el = document.createElement("div");
  el.className = `toast ${type}`;
  const icon = type === "success" ? "✓" : "✕";
  el.innerHTML = `<span class="t-icon">${icon}</span><span>${message}</span>`;
  root.appendChild(el);
  setTimeout(() => {
    el.style.opacity = "0";
    el.style.transition = "opacity 0.2s ease";
    setTimeout(() => el.remove(), 200);
  }, 2800);
}

function initials(name) {
  return name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0].toUpperCase())
    .join("");
}

function avatarHtml(user, size = "") {
  if (user.profile_photo) {
    return `<div class="avatar ${size}"><img src="/media/${user.profile_photo}" alt="${user.name}" loading="lazy"></div>`;
  }
  return `<div class="avatar ${size}">${initials(user.name)}</div>`;
}

function fmtDate(iso) {
  return new Date(iso).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
}

function fmtDateTime(iso) {
  const d = new Date(iso);
  return d.toLocaleDateString(undefined, { day: "numeric", month: "short" }) +
    " · " + d.toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" });
}

function esc(value) {
  const div = document.createElement("div");
  div.textContent = value == null ? "" : String(value);
  return div.innerHTML;
}

function logout() {
  api("/api/auth/logout", { method: "POST" }).finally(() => {
    clearToken();
    location.href = "/login";
  });
}
