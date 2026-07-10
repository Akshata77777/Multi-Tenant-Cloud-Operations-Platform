/**
 * WebSocket client — connects to the backend for real-time notifications
 * and shows a toast when a new alert arrives.
 */
function connectWebSocket() {
  const wsUrl = "ws://localhost:8000/ws/notifications";
  let socket;

  try {
    socket = new WebSocket(wsUrl);
  } catch (e) {
    console.warn("WebSocket connection failed:", e);
    return;
  }

  socket.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data);
      if (data.type === "notification") {
        const severityType = data.severity === "critical" ? "error" : data.severity === "warning" ? "warning" : "success";
        showToast(`${data.title}: ${data.message}`, severityType);
        updateNotificationBadge();
      }
    } catch (e) {
      console.warn("Invalid WS message", e);
    }
  };

  socket.onclose = () => {
    setTimeout(connectWebSocket, 5000); // auto-reconnect
  };

  socket.onerror = () => socket.close();
}

async function updateNotificationBadge() {
  const badge = document.getElementById("notificationBadge");
  if (!badge) return;
  try {
    const notifications = await Api.get("/notifications", { limit: 50 });
    const unread = notifications.filter(n => !n.is_read).length;
    badge.textContent = unread;
    badge.style.display = unread > 0 ? "inline-block" : "none";
  } catch (e) { /* ignore */ }
}

document.addEventListener("DOMContentLoaded", () => {
  if (Api.getToken()) {
    connectWebSocket();
    updateNotificationBadge();
  }
});
