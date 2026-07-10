/**
 * Dashboard page logic — loads summary cards, recent activity, and Chart.js trend charts.
 */
let deploymentChart, healthChart, alertChart;

async function loadDashboard() {
  try {
    const summary = await Api.get("/analytics/dashboard-summary");
    document.getElementById("statTenants").textContent = summary.total_tenants;
    document.getElementById("statDeployments").textContent = summary.total_deployments;
    document.getElementById("statHealthy").textContent = summary.healthy_deployments;
    document.getElementById("statWarning").textContent = summary.warning_deployments;
    document.getElementById("statCritical").textContent = summary.critical_deployments;
    document.getElementById("statAlerts").textContent = summary.active_alerts;
    document.getElementById("statMaintenance").textContent = summary.tenants_in_maintenance;

    const activityList = document.getElementById("recentActivityList");
    activityList.innerHTML = "";
    summary.recent_activities.forEach(a => {
      activityList.insertAdjacentHTML("beforeend", `
        <li class="list-group-item d-flex justify-content-between align-items-start">
          <div>
            <div class="fw-semibold">${a.action.replaceAll('_', ' ')}</div>
            <div class="text-muted small">${a.details || ''}</div>
          </div>
          <span class="text-muted small">${formatDate(a.timestamp)}</span>
        </li>`);
    });

    const trends = await Api.get("/analytics/trends", { days: 7 });
    renderCharts(trends);
  } catch (err) {
    showToast(err.message, "error");
  }
}

function renderCharts(trends) {
  const deploymentCtx = document.getElementById("deploymentTrendChart");
  const healthCtx = document.getElementById("healthTrendChart");
  const alertCtx = document.getElementById("alertTrendChart");

  if (deploymentChart) deploymentChart.destroy();
  if (healthChart) healthChart.destroy();
  if (alertChart) alertChart.destroy();

  deploymentChart = new Chart(deploymentCtx, {
    type: "line",
    data: {
      labels: trends.labels,
      datasets: [{
        label: "New Deployments",
        data: trends.deployment_trend,
        borderColor: "#2563eb",
        backgroundColor: "rgba(37,99,235,0.1)",
        fill: true,
        tension: 0.3,
      }],
    },
    options: { responsive: true, plugins: { legend: { display: false } } },
  });

  healthChart = new Chart(healthCtx, {
    type: "bar",
    data: {
      labels: trends.labels,
      datasets: [
        { label: "Healthy", data: trends.health_trend.healthy, backgroundColor: "#16a34a" },
        { label: "Warning", data: trends.health_trend.warning, backgroundColor: "#d97706" },
        { label: "Critical", data: trends.health_trend.critical, backgroundColor: "#dc2626" },
      ],
    },
    options: { responsive: true, scales: { x: { stacked: true }, y: { stacked: true } } },
  });

  alertChart = new Chart(alertCtx, {
    type: "line",
    data: {
      labels: trends.labels,
      datasets: [{
        label: "Alerts",
        data: trends.alert_trend,
        borderColor: "#dc2626",
        backgroundColor: "rgba(220,38,38,0.1)",
        fill: true,
        tension: 0.3,
      }],
    },
    options: { responsive: true, plugins: { legend: { display: false } } },
  });
}

document.addEventListener("DOMContentLoaded", () => {
  requireAuth();
  loadDashboard();
});
