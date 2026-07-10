/**
 * Analytics page logic — deeper trend charts and tenant activity breakdown.
 */
let analyticsHealthChart, analyticsAlertChart, tenantActivityChart;

async function loadAnalytics() {
  try {
    const trends = await Api.get("/analytics/trends", { days: 14 });
    const tenantActivity = await Api.get("/analytics/tenant-activity");
    renderAnalyticsCharts(trends, tenantActivity);
  } catch (err) {
    showToast(err.message, "error");
  }
}

function renderAnalyticsCharts(trends, tenantActivity) {
  const healthCtx = document.getElementById("analyticsHealthChart");
  const alertCtx = document.getElementById("analyticsAlertChart");
  const tenantCtx = document.getElementById("tenantActivityChart");

  if (analyticsHealthChart) analyticsHealthChart.destroy();
  if (analyticsAlertChart) analyticsAlertChart.destroy();
  if (tenantActivityChart) tenantActivityChart.destroy();

  analyticsHealthChart = new Chart(healthCtx, {
    type: "line",
    data: {
      labels: trends.labels,
      datasets: [
        { label: "Healthy", data: trends.health_trend.healthy, borderColor: "#16a34a", tension: 0.3 },
        { label: "Warning", data: trends.health_trend.warning, borderColor: "#d97706", tension: 0.3 },
        { label: "Critical", data: trends.health_trend.critical, borderColor: "#dc2626", tension: 0.3 },
      ],
    },
    options: { responsive: true },
  });

  analyticsAlertChart = new Chart(alertCtx, {
    type: "bar",
    data: {
      labels: trends.labels,
      datasets: [{ label: "Alerts", data: trends.alert_trend, backgroundColor: "#2563eb" }],
    },
    options: { responsive: true, plugins: { legend: { display: false } } },
  });

  tenantActivityChart = new Chart(tenantCtx, {
    type: "doughnut",
    data: {
      labels: tenantActivity.map(t => t.tenant),
      datasets: [{
        data: tenantActivity.map(t => t.deployment_count),
        backgroundColor: ["#2563eb","#16a34a","#d97706","#dc2626","#7c3aed","#0891b2","#db2777"],
      }],
    },
    options: { responsive: true },
  });
}

document.addEventListener("DOMContentLoaded", () => {
  requireAuth();
  loadAnalytics();
});
