/**
 * Audit Logs page logic — read-only paginated audit trail.
 */
async function loadAuditLogs() {
  try {
    const logs = await Api.get("/audit-logs", { limit: 100 });
    renderAuditLogs(logs);
  } catch (err) {
    showToast(err.message, "error");
  }
}

function renderAuditLogs(logs) {
  const tbody = document.getElementById("auditLogsTableBody");
  tbody.innerHTML = "";
  if (logs.length === 0) {
    tbody.innerHTML = `<tr><td colspan="4" class="text-center text-muted py-4">No audit logs found</td></tr>`;
    return;
  }
  logs.forEach(log => {
    tbody.insertAdjacentHTML("beforeend", `
      <tr>
        <td><span class="badge bg-soft-primary">${log.action.replaceAll('_', ' ')}</span></td>
        <td>${log.details || '-'}</td>
        <td>${log.user_id || 'System'}</td>
        <td>${formatDate(log.timestamp)}</td>
      </tr>`);
  });
}

document.addEventListener("DOMContentLoaded", () => {
  requireAuth();
  loadAuditLogs();
});
