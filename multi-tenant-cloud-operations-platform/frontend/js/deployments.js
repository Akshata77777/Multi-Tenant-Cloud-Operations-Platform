/**
 * Deployments page logic — list, filter by tenant, create, edit, delete.
 */
let deploymentModal, tenantsList = [];

async function loadTenantsDropdown() {
  tenantsList = await Api.get("/tenants");
  const select = document.getElementById("deploymentTenant");
  const filterSelect = document.getElementById("tenantFilter");
  select.innerHTML = tenantsList.map(t => `<option value="${t.id}">${t.name}</option>`).join("");
  filterSelect.innerHTML = `<option value="">All Tenants</option>` +
    tenantsList.map(t => `<option value="${t.id}">${t.name}</option>`).join("");
}

async function loadDeployments() {
  const tenantId = document.getElementById("tenantFilter").value;
  const search = document.getElementById("deploymentSearchInput").value;
  try {
    const params = {};
    if (tenantId) params.tenant_id = tenantId;
    if (search) params.search = search;
    const deployments = await Api.get("/deployments", params);
    renderDeploymentsTable(deployments);
  } catch (err) {
    showToast(err.message, "error");
  }
}

function tenantName(id) {
  const t = tenantsList.find(t => t.id === id);
  return t ? t.name : "-";
}

function renderDeploymentsTable(deployments) {
  const tbody = document.getElementById("deploymentsTableBody");
  tbody.innerHTML = "";
  if (deployments.length === 0) {
    tbody.innerHTML = `<tr><td colspan="10" class="text-center text-muted py-4">No deployments found</td></tr>`;
    return;
  }
  deployments.forEach(d => {
    tbody.insertAdjacentHTML("beforeend", `
      <tr>
        <td class="fw-semibold">${d.name}</td>
        <td>${tenantName(d.tenant_id)}</td>
        <td>${d.environment}</td>
        <td><code>${d.docker_image || "-"}</code></td>
        <td>${d.host_port ? `${d.host_port} &rarr; ${d.container_port}` : "-"}</td>
        <td>${d.version}</td>
        <td>${statusBadge(d.status)}</td>
        <td>${healthBadge(d.health_status)}</td>
        <td>${formatDate(d.last_checked)}</td>
        <td>
          <button class="btn btn-sm btn-outline-primary" onclick="editDeployment('${d.id}')"><i class="bi bi-pencil"></i></button>
          <button class="btn btn-sm btn-outline-danger" onclick="deleteDeployment('${d.id}')"><i class="bi bi-trash"></i></button>
        </td>
      </tr>`);
  });
}

let deploymentsCache = [];

function openCreateDeploymentModal() {
  document.getElementById("deploymentForm").reset();
  document.getElementById("deploymentId").value = "";
  document.getElementById("deploymentModalLabel").textContent = "Add Deployment";
  document.getElementById("deploymentStatusField").classList.add("d-none");
  document.getElementById("deploymentTenant").disabled = false;
  deploymentModal.show();
}

async function editDeployment(id) {
  const deployments = await Api.get("/deployments");
  deploymentsCache = deployments;
  const d = deployments.find(x => x.id === id);
  if (!d) return;
  document.getElementById("deploymentId").value = d.id;
  document.getElementById("deploymentName").value = d.name;
  document.getElementById("deploymentTenant").value = d.tenant_id;
  document.getElementById("deploymentTenant").disabled = true; // tenant can't change after creation
  document.getElementById("deploymentImage").value = d.docker_image || "";
  document.getElementById("deploymentHostPort").value = d.host_port || "";
  document.getElementById("deploymentContainerPort").value = d.container_port || "";
  document.getElementById("deploymentEnv").value = d.environment;
  document.getElementById("deploymentVersion").value = d.version;
  document.getElementById("deploymentStatusField").classList.remove("d-none");
  document.getElementById("deploymentStatus").value = d.status;
  document.getElementById("deploymentModalLabel").textContent = "Edit Deployment";
  deploymentModal.show();
}

async function saveDeployment(e) {
  e.preventDefault();
  const id = document.getElementById("deploymentId").value;
  const dockerImage = document.getElementById("deploymentImage").value.trim();
  const hostPort = parseInt(document.getElementById("deploymentHostPort").value, 10);
  const containerPort = parseInt(document.getElementById("deploymentContainerPort").value, 10);

  try {
    if (id) {
      const payload = {
        name: document.getElementById("deploymentName").value,
        environment: document.getElementById("deploymentEnv").value,
        version: document.getElementById("deploymentVersion").value,
        status: document.getElementById("deploymentStatus").value,
        docker_image: dockerImage,
        host_port: hostPort,
        container_port: containerPort,
      };
      await Api.put(`/deployments/${id}`, payload);
      showToast("Deployment updated");
    } else {
      const payload = {
        name: document.getElementById("deploymentName").value,
        tenant_id: document.getElementById("deploymentTenant").value,
        environment: document.getElementById("deploymentEnv").value,
        version: document.getElementById("deploymentVersion").value,
        docker_image: dockerImage,
        host_port: hostPort,
        container_port: containerPort,
      };
      await Api.post("/deployments", payload);
      showToast("Deployment created — container is starting up");
    }
    deploymentModal.hide();
    loadDeployments();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function deleteDeployment(id) {
  if (!confirm("Delete this deployment?")) return;
  try {
    await Api.delete(`/deployments/${id}`);
    showToast("Deployment deleted");
    loadDeployments();
  } catch (err) {
    showToast(err.message, "error");
  }
}

document.addEventListener("DOMContentLoaded", async () => {
  requireAuth();
  deploymentModal = new bootstrap.Modal(document.getElementById("deploymentModal"));
  await loadTenantsDropdown();
  loadDeployments();

  document.getElementById("deploymentForm").addEventListener("submit", saveDeployment);
  document.getElementById("addDeploymentBtn").addEventListener("click", openCreateDeploymentModal);
  document.getElementById("tenantFilter").addEventListener("change", loadDeployments);
  document.getElementById("deploymentSearchInput").addEventListener("input", loadDeployments);
});
