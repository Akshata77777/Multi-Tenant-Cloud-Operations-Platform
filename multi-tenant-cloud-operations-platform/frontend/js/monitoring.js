/**
 * Monitoring page logic — deployment health table + Configuration Consistency
 * Check (a single, secondary feature accessible per-deployment).
 */
let monitoringDeployments = [];

async function loadMonitoring() {
  try {
    monitoringDeployments = await Api.get("/deployments");
    renderMonitoringTable(monitoringDeployments);
  } catch (err) {
    showToast(err.message, "error");
  }
}

function dockerStatusBadge(status) {
  if (!status) return `<span class="badge bg-secondary">Not found</span>`;
  const map = {
    running: "badge-healthy",
    exited: "badge-critical",
    dead: "badge-critical",
    paused: "badge-warning",
    restarting: "badge-warning",
    created: "badge-warning",
  };
  const label = status.charAt(0).toUpperCase() + status.slice(1);
  return `<span class="badge ${map[status] || 'bg-secondary'}">${label}</span>`;
}

function renderMonitoringTable(deployments) {
  const tbody = document.getElementById("monitoringTableBody");
  tbody.innerHTML = "";
  deployments.forEach(d => {
    tbody.insertAdjacentHTML("beforeend", `
      <tr>
        <td class="fw-semibold">${d.name}</td>
        <td>${d.environment}</td>
        <td>${dockerStatusBadge(d.last_docker_status)}</td>
        <td>${healthBadge(d.health_status)}</td>
        <td>${formatDate(d.last_checked)}</td>
        <td><span class="badge ${d.config_status === 'consistent' ? 'badge-healthy' : 'badge-warning'}">${d.config_status.replace('_', ' ')}</span></td>
        <td>
          <button class="btn btn-sm btn-outline-secondary" onclick="runConfigCheck('${d.id}')">
            <i class="bi bi-arrow-repeat"></i> Check Config
          </button>
        </td>
      </tr>`);
  });
}

async function runConfigCheck(deploymentId) {
  try {
    const result = await Api.get(`/monitoring/deployments/${deploymentId}/config-check`);
    showToast(`Configuration status: ${result.config_status.replace('_', ' ')}`);
    loadMonitoring();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function runHealthCheckNow() {
  try {
    const result = await Api.post("/monitoring/health-check/run");
    showToast(`Health check completed. ${result.changed_count} deployment(s) updated.`);
    loadMonitoring();
  } catch (err) {
    showToast(err.message, "error");
  }
}

document.addEventListener("DOMContentLoaded", () => {
  requireAuth();
  loadMonitoring();
  document.getElementById("runHealthCheckBtn").addEventListener("click", runHealthCheckNow);
});
