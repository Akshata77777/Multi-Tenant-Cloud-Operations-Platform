/**
 * Central API client — wraps fetch(), attaches JWT, and handles common errors.
 */
const API_BASE_URL = "http://localhost:8000/api";

const Api = {
  getToken() {
    return localStorage.getItem("access_token");
  },

  setToken(token) {
    localStorage.setItem("access_token", token);
  },

  clearToken() {
    localStorage.removeItem("access_token");
    localStorage.removeItem("current_user");
  },

  async request(method, endpoint, body = null, params = null) {
    let url = `${API_BASE_URL}${endpoint}`;
    if (params) {
      const query = new URLSearchParams(params).toString();
      url += `?${query}`;
    }

    const headers = { "Content-Type": "application/json" };
    const token = this.getToken();
    if (token) headers["Authorization"] = `Bearer ${token}`;

    showSpinner();
    try {
      const response = await fetch(url, {
        method,
        headers,
        body: body ? JSON.stringify(body) : null,
      });

      if (response.status === 401) {
        this.clearToken();
        window.location.href = "login.html";
        return null;
      }

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || errorData.message || "Request failed");
      }

      if (response.status === 204) return null;
      return await response.json();
    } finally {
      hideSpinner();
    }
  },

  get(endpoint, params) { return this.request("GET", endpoint, null, params); },
  post(endpoint, body) { return this.request("POST", endpoint, body); },
  put(endpoint, body) { return this.request("PUT", endpoint, body); },
  patch(endpoint, body) { return this.request("PATCH", endpoint, body); },
  delete(endpoint) { return this.request("DELETE", endpoint); },
};

function showSpinner() {
  const el = document.getElementById("spinnerOverlay");
  if (el) el.style.display = "flex";
}

function hideSpinner() {
  const el = document.getElementById("spinnerOverlay");
  if (el) el.style.display = "none";
}

function showToast(message, type = "success") {
  const container = document.getElementById("toastContainer");
  if (!container) return;

  const toastId = `toast-${Date.now()}`;
  const bgClass = type === "error" ? "text-bg-danger" : type === "warning" ? "text-bg-warning" : "text-bg-success";

  const toastHtml = `
    <div id="${toastId}" class="toast ${bgClass}" role="alert">
      <div class="d-flex">
        <div class="toast-body">${message}</div>
        <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
      </div>
    </div>`;
  container.insertAdjacentHTML("beforeend", toastHtml);
  const toastEl = document.getElementById(toastId);
  const toast = new bootstrap.Toast(toastEl, { delay: 4000 });
  toast.show();
  toastEl.addEventListener("hidden.bs.toast", () => toastEl.remove());
}

function formatDate(dateStr) {
  if (!dateStr) return "-";
  const d = new Date(dateStr);
  return d.toLocaleString();
}

function healthBadge(status) {
  const map = { healthy: "badge-healthy", warning: "badge-warning", critical: "badge-critical" };
  return `<span class="badge ${map[status] || 'bg-secondary'}">${status}</span>`;
}

function statusBadge(status) {
  const map = { running: "badge-running", stopped: "badge-stopped" };
  return `<span class="badge ${map[status] || 'bg-secondary'}">${status}</span>`;
}
