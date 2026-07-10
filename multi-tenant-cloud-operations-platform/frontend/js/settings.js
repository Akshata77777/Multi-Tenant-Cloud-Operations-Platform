/**
 * Settings page logic — monitoring interval, email config, notification toggles.
 */
async function loadSettings() {
  try {
    const settings = await Api.get("/settings");
    document.getElementById("monitoringInterval").value = settings.monitoring_interval_seconds;
    document.getElementById("smtpHost").value = settings.smtp_host || "";
    document.getElementById("smtpPort").value = settings.smtp_port || "";
    document.getElementById("smtpUser").value = settings.smtp_user || "";
    document.getElementById("emailEnabled").checked = settings.email_enabled;
    document.getElementById("inAppEnabled").checked = settings.in_app_notifications_enabled;
    document.getElementById("realtimeEnabled").checked = settings.realtime_notifications_enabled;
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function saveSettings(e) {
  e.preventDefault();
  const payload = {
    monitoring_interval_seconds: parseInt(document.getElementById("monitoringInterval").value),
    smtp_host: document.getElementById("smtpHost").value || null,
    smtp_port: document.getElementById("smtpPort").value ? parseInt(document.getElementById("smtpPort").value) : null,
    smtp_user: document.getElementById("smtpUser").value || null,
    email_enabled: document.getElementById("emailEnabled").checked,
    in_app_notifications_enabled: document.getElementById("inAppEnabled").checked,
    realtime_notifications_enabled: document.getElementById("realtimeEnabled").checked,
  };
  try {
    await Api.put("/settings", payload);
    showToast("Settings saved successfully");
  } catch (err) {
    showToast(err.message, "error");
  }
}

document.addEventListener("DOMContentLoaded", () => {
  requireAuth();
  loadSettings();
  document.getElementById("settingsForm").addEventListener("submit", saveSettings);
});
