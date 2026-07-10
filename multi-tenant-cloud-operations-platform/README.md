# Multi-Tenant Cloud Operations Platform

A cloud-native web platform that enables administrators to centrally manage and
monitor deployments across multiple tenants — including health monitoring,
policy management, real-time notifications, audit logging, and analytics.

Configuration Consistency Check is included as **one minor feature** within
Deployment Monitoring; it is not the focus of the platform.

---

## 1. Tech Stack

**Backend:** FastAPI, Python 3.12, SQLAlchemy, PostgreSQL, JWT Auth, APScheduler, WebSockets, Pydantic, Uvicorn
**Frontend:** HTML5, CSS3, Vanilla JavaScript, Bootstrap 5, Chart.js
**Infrastructure:** Docker, Docker Compose

---

## 2. Folder Structure

```
multi-tenant-cloud-operations-platform/
├── backend/
│   ├── api/            REST route handlers (one file per resource)
│   ├── auth/            JWT + password hashing + auth dependencies
│   ├── database/        SQLAlchemy engine, session, declarative base
│   ├── middleware/       Request logging + global exception handlers
│   ├── models/          SQLAlchemy ORM models (7 tables)
│   ├── schemas/         Pydantic request/response schemas
│   ├── services/        Business logic (Service Layer / Repository pattern)
│   ├── scheduler/       APScheduler background health-check job
│   ├── websocket/       WebSocket connection manager for real-time alerts
│   ├── utils/           Logger, email utility
│   ├── config.py        Environment-based settings
│   ├── main.py          FastAPI app entry point
│   ├── seed.py          Creates the first admin user + demo data
│   └── requirements.txt
│
├── frontend/
│   ├── css/style.css     Shared styling (sidebar, cards, badges, tables)
│   ├── js/                One JS file per page + shared api.js/auth.js/websocket.js
│   ├── login.html
│   ├── dashboard.html
│   ├── tenants.html
│   ├── deployments.html
│   ├── monitoring.html
│   ├── analytics.html
│   ├── notifications.html
│   ├── audit_logs.html
│   └── settings.html
│
├── docker/
│   ├── Dockerfile.backend
│   └── Dockerfile.frontend
│
├── docker-compose.yml
└── README.md
```

---

## 3. User Roles

| Role | Access |
|---|---|
| **System Administrator** | Full access: manage tenants, view all deployments, configure policies, manage notifications/settings, view analytics & audit logs, toggle maintenance mode |
| **Tenant Administrator** | Scoped to their own tenant: view deployments, monitor health, receive notifications, view audit logs, update tenant settings |
| **DevOps Engineer** | Monitor deployments, check status/health, receive alerts, view deployment history |

---

## 4. Installation Guide

### Option A — Docker (recommended)

**Prerequisites:** Docker & Docker Compose installed, with the Docker Engine
reachable via `/var/run/docker.sock` (this is the default on Docker Desktop
for Mac/Windows/Linux). The backend container now mounts this socket so it
can create and manage **real** containers on your behalf (see §6).

```bash
# From the project root
docker-compose up --build -d

# Wait ~10s for the DB and backend to become healthy, then seed the first admin user:
docker exec -it cloudops-backend python seed.py
```

- Backend API: **http://localhost:8000**
- API Docs (Swagger): **http://localhost:8000/docs**
- Frontend: **http://localhost:8080/login.html**

**Default login:** `admin@cloudops.local` / `Admin@123`

> **Upgrading from an earlier version of this project?** The `deployments`
> table gained new columns (`container_id`, `docker_image`, `host_port`,
> `container_port`, `last_docker_status`). Since the project uses
> `Base.metadata.create_all()` rather than migrations, an **existing**
> Postgres volume won't pick up the new columns automatically. Run
> `docker-compose down -v` once to drop the old volume and start fresh
> (or add the columns manually with `ALTER TABLE`).

To stop:
```bash
docker-compose down          # stop containers
docker-compose down -v       # stop containers AND remove DB volume
```

### Option B — Manual / Local Development

**Backend:**
```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Ensure PostgreSQL is running locally and update DATABASE_URL in config.py
# or set it via environment variable / .env file, e.g.:
# DATABASE_URL=postgresql://cloudops:cloudops123@localhost:5432/cloudops_db

python seed.py                  # creates first admin user
uvicorn main:app --reload --port 8000
```

**Frontend:**
```bash
cd frontend
# Serve statically, e.g.:
python -m http.server 8080
# Open http://localhost:8080/login.html
```

> Note: `frontend/js/api.js` points to `http://localhost:8000/api` by default.
> Update `API_BASE_URL` there if your backend runs elsewhere.

---

## 5. API Documentation

FastAPI auto-generates interactive API docs once the backend is running:

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### Key Endpoint Groups

| Prefix | Purpose |
|---|---|
| `POST /api/auth/login` | Login, returns JWT |
| `GET /api/auth/me` | Current user info |
| `POST /api/auth/register` | Create user (System Admin only) |
| `/api/tenants` | Tenant CRUD + maintenance mode toggle |
| `/api/deployments` | Deployment CRUD + heartbeat endpoint |
| `/api/monitoring/health-check/run` | Manually trigger a health check pass |
| `/api/monitoring/deployments/{id}/config-check` | Configuration Consistency Check (secondary feature) |
| `/api/policies` | Policy CRUD (Alert Only / Manual Approval / Auto Action) |
| `/api/notifications` | List/create/mark-read notifications |
| `/api/audit-logs` | Read-only audit trail |
| `/api/analytics/dashboard-summary` | Dashboard summary cards |
| `/api/analytics/trends` | Chart.js trend data |
| `/api/settings` | Global platform settings (System Admin only) |
| `WS /ws/notifications` | Real-time WebSocket notification stream |

All endpoints except `/api/auth/login` require a `Bearer <token>` header.

---

## 6. How Monitoring Works (Real Docker Integration)

Deployments are backed by **real Docker containers**, created and managed
through the Docker SDK for Python (`services/docker_service.py` — the only
module that talks to the Docker Engine directly).

1. **Creating a deployment** (`POST /api/deployments`) validates the image
   against a whitelist (`nginx`, `httpd`, `python`, `node`, `redis`, `mysql`,
   `postgres`, `ubuntu`), then runs `client.containers.run(...)` with the
   requested image and port mapping. The resulting `container_id` and status
   are stored alongside the deployment record.
2. **APScheduler** (`scheduler/health_scheduler.py`) runs a background job
   every `monitoring_interval_seconds` (default 30s, configurable in
   Settings). Each run:
   - Inspects every deployment's real container via `docker_service.inspect_container()`
     and reads its actual Docker status (`running` / `exited` / `paused` /
     `restarting` / `dead` / `created`, or "not found" if it was removed
     outside the platform).
   - Maps that status to **Healthy / Warning / Critical** (`services/health_service.py`).
   - Refreshes `current_config` with the container's live image/ports, then
     runs the **Configuration Drift** check — a dict comparison against
     `desired_config` (`services/config_check_service.py`) — flagging
     `consistent` or `configuration_changed`.
   - Dispatches notifications on health changes AND on specific container
     events (exited, restarting/unhealthy, removed), unless the tenant is in
     **Maintenance Mode**.
3. **Editing** a deployment's image/ports recreates the container (stop +
   remove old, run new) so the running container always matches what's
   declared. **Deleting** a deployment stops and removes its container before
   deleting the database record.
4. Dashboard "Healthy"/"Critical" counts and Analytics charts are derived
   directly from these real, per-container health values — nothing is
   randomly generated.
5. All container lifecycle events (create/remove/recreate) and state changes
   are recorded in the **Audit Log**.

---

## 7. Deployment Guide (Production Notes)

- Change `JWT_SECRET_KEY` in `docker-compose.yml` / environment variables before
  deploying anywhere beyond local evaluation.
- Configure real SMTP credentials via the Settings page (or environment
  variables) to enable email notifications — otherwise the platform safely
  no-ops and logs what would have been sent.
- The Postgres data is persisted in the `cloudops-db-data` Docker volume.
- For HTTPS/production hosting, place the frontend + backend behind a reverse
  proxy (e.g., Nginx or Traefik) and terminate TLS there.
- Horizontal scaling: the backend is stateless aside from the in-memory
  WebSocket connection list, so for multi-instance deployments a pub/sub layer
  (e.g., Redis) would be needed to fan out WebSocket broadcasts across instances.

---

## 8. Coding Practices Used

- **Clean Architecture / Service Layer:** API routes stay thin; all business
  logic lives in `services/`, keeping routes, validation, and persistence
  concerns separate.
- **Repository-style data access:** Services encapsulate all SQLAlchemy queries;
  routes never touch the ORM directly.
- **Type hints** throughout for editor support and readability.
- **Pydantic schemas** separate API contracts from ORM models.
- **Centralized exception handling** via FastAPI exception handlers.
- **Structured logging** via a shared logger utility and request-logging middleware.
- **JWT-based auth** with role-based access control (`require_roles` dependency).

---

## 9. Sample Login Credentials (after seeding)

| Email | Password | Role |
|---|---|---|
| admin@cloudops.local | Admin@123 | System Administrator |

Use `POST /api/auth/register` (as this admin) to create Tenant Administrator
and DevOps Engineer accounts for further testing.
