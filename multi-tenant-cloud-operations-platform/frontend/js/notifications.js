/**
 * Notifications page logic — list notifications, mark as read.
 */
async function loadNotifications() {
  try {
    const notifications = await Api.get("/notifications", { limit: 100 });
    renderNotifications(notifications);
  } catch (err) {
    showToast(err.message, "error");
  }
}

function renderNotifications(notifications) {
  const list = document.getElementById("notificationsList");
  list.innerHTML = "";
  if (notifications.length === 0) {
    list.innerHTML = `<div class="text-center text-muted py-5">No notifications yet</div>`;
    return;
  }
  notifications.forEach(n => {
    const severityIcon = { info: "bi-info-circle text-primary", warning: "bi-exclamation-triangle text-warning", critical: "bi-exclamation-octagon text-danger" }[n.severity];
    list.insertAdjacentHTML("beforeend", `
      <div class="list-group-item d-flex justify-content-between align-items-start ${n.is_read ? 'opacity-75' : ''}">
        <div class="d-flex gap-3">
          <i class="bi ${severityIcon} fs-4"></i>
          <div>
            <div class="fw-semibold">${n.title} ${!n.is_read ? '<span class="badge bg-primary ms-1">New</span>' : ''}</div>
            <div class="text-muted small">${n.message}</div>
            <div class="text-muted small mt-1">${formatDate(n.created_at)}</div>
          </div>
        </div>
        ${!n.is_read ? `<button class="btn btn-sm btn-outline-secondary" onclick="markRead('${n.id}')">Mark read</button>` : ''}
      </div>`);
  });
}

async function markRead(id) {
  try {
    await Api.patch(`/notifications/${id}/read`);
    loadNotifications();
    updateNotificationBadge();
  } catch (err) {
    showToast(err.message, "error");
  }
}

document.addEventListener("DOMContentLoaded", () => {
  requireAuth();
  loadNotifications();
});
