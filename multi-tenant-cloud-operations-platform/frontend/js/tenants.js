/**
 * Tenants page logic — list, search, create, edit, delete, maintenance toggle.
 */
let tenantModal, tenantsCache = [];

async function loadTenants(search = "") {
  try {
    const params = search ? { search } : {};
    tenantsCache = await Api.get("/tenants", params);
    renderTenantsTable(tenantsCache);
  } catch (err) {
    showToast(err.message, "error");
  }
}

function renderTenantsTable(tenants) {
  const tbody = document.getElementById("tenantsTableBody");
  tbody.innerHTML = "";
  if (tenants.length === 0) {
    tbody.innerHTML = `<tr><td colspan="6" class="text-center text-muted py-4">No tenants found</td></tr>`;
    return;
  }
  tenants.forEach(t => {
    tbody.insertAdjacentHTML("beforeend", `
      <tr>
        <td class="fw-semibold">${t.name}</td>
        <td>${t.contact_email || '-'}</td>
        <td>${t.maintenance_mode ? '<span class="badge bg-soft-warning">ON</span>' : '<span class="badge bg-light text-dark">OFF</span>'}</td>
        <td>${t.is_active ? '<span class="badge badge-healthy">Active</span>' : '<span class="badge badge-stopped">Inactive</span>'}</td>
        <td>${formatDate(t.created_at)}</td>
        <td>
          <button class="btn btn-sm btn-outline-primary" onclick="editTenant('${t.id}')"><i class="bi bi-pencil"></i></button>
          <button class="btn btn-sm btn-outline-warning" onclick="toggleMaintenance('${t.id}', ${!t.maintenance_mode})">${t.maintenance_mode ? 'Disable' : 'Enable'} Maint.</button>
          <button class="btn btn-sm btn-outline-danger" onclick="deleteTenant('${t.id}')"><i class="bi bi-trash"></i></button>
        </td>
      </tr>`);
  });
}

function openCreateTenantModal() {
  document.getElementById("tenantForm").reset();
  document.getElementById("tenantId").value = "";
  document.getElementById("tenantModalLabel").textContent = "Add Tenant";
  tenantModal.show();
}

async function editTenant(id) {
  const tenant = tenantsCache.find(t => t.id === id);
  if (!tenant) return;
  document.getElementById("tenantId").value = tenant.id;
  document.getElementById("tenantName").value = tenant.name;
  document.getElementById("tenantEmail").value = tenant.contact_email || "";
  document.getElementById("tenantDescription").value = tenant.description || "";
  document.getElementById("tenantModalLabel").textContent = "Edit Tenant";
  tenantModal.show();
}

async function saveTenant(e) {
  e.preventDefault();
  const id = document.getElementById("tenantId").value;
  const payload = {
    name: document.getElementById("tenantName").value,
    contact_email: document.getElementById("tenantEmail").value || null,
    description: document.getElementById("tenantDescription").value || null,
  };

  try {
    if (id) {
      await Api.put(`/tenants/${id}`, payload);
      showToast("Tenant updated successfully");
    } else {
      await Api.post("/tenants", payload);
      showToast("Tenant created successfully");
    }
    tenantModal.hide();
    loadTenants();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function toggleMaintenance(id, enabled) {
  try {
    await Api.patch(`/tenants/${id}/maintenance?enabled=${enabled}`);
    showToast(`Maintenance mode ${enabled ? 'enabled' : 'disabled'}`);
    loadTenants();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function deleteTenant(id) {
  if (!confirm("Are you sure you want to delete this tenant? This will remove all associated deployments.")) return;
  try {
    await Api.delete(`/tenants/${id}`);
    showToast("Tenant deleted");
    loadTenants();
  } catch (err) {
    showToast(err.message, "error");
  }
}

document.addEventListener("DOMContentLoaded", () => {
  requireAuth();
  tenantModal = new bootstrap.Modal(document.getElementById("tenantModal"));
  loadTenants();

  document.getElementById("tenantForm").addEventListener("submit", saveTenant);
  document.getElementById("addTenantBtn").addEventListener("click", openCreateTenantModal);
  document.getElementById("tenantSearchInput").addEventListener("input", (e) => loadTenants(e.target.value));
});
