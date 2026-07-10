/**
 * Handles login form submission and route protection.
 */
function requireAuth() {
  if (!Api.getToken()) {
    window.location.href = "login.html";
  }
}

function loadCurrentUser() {
  const userStr = localStorage.getItem("current_user");
  if (!userStr) return null;
  return JSON.parse(userStr);
}

function renderUserBadge() {
  const user = loadCurrentUser();
  const el = document.getElementById("currentUserName");
  const roleEl = document.getElementById("currentUserRole");
  if (user && el) {
    el.textContent = user.full_name;
    if (roleEl) roleEl.textContent = user.role.replace("_", " ");
  }
}

function logout() {
  Api.clearToken();
  window.location.href = "login.html";
}

document.addEventListener("DOMContentLoaded", () => {
  const loginForm = document.getElementById("loginForm");
  if (loginForm) {
    loginForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const email = document.getElementById("email").value.trim();
      const password = document.getElementById("password").value;
      const errorBox = document.getElementById("loginError");
      errorBox.classList.add("d-none");

      try {
        const result = await Api.post("/auth/login", { email, password });
        Api.setToken(result.access_token);
        localStorage.setItem("current_user", JSON.stringify(result.user));
        window.location.href = "dashboard.html";
      } catch (err) {
        errorBox.textContent = err.message || "Login failed";
        errorBox.classList.remove("d-none");
      }
    });
  }

  const logoutBtn = document.getElementById("logoutBtn");
  if (logoutBtn) logoutBtn.addEventListener("click", logout);

  renderUserBadge();
});
