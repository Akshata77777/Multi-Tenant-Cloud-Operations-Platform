"""
Health service — evaluates deployment health from REAL Docker container
state (via docker_service), instead of simulated heartbeats.

Health rules:
  - HEALTHY:  container status == "running"
  - WARNING:  container status is "restarting", "paused", or "created"
  - CRITICAL: container status is "exited"/"dead", or the container no
              longer exists at all (removed outside the platform)
"""
from datetime import datetime
from sqlalchemy.orm import Session
from typing import List, Optional

from models.deployment import Deployment, DeploymentStatus, HealthStatus
from services import notification_service, audit_service, docker_service
from utils.logger import get_logger

logger = get_logger(__name__)

DOCKER_STATUS_TO_HEALTH = {
    "running": HealthStatus.HEALTHY,
    "restarting": HealthStatus.WARNING,
    "paused": HealthStatus.WARNING,
    "created": HealthStatus.WARNING,
    "exited": HealthStatus.CRITICAL,
    "dead": HealthStatus.CRITICAL,
}

# Container-state transitions that warrant a dedicated notification,
# beyond the general health-status-changed notification.
CONTAINER_EVENT_NOTIFICATIONS = {
    "exited": ("Container exited", "warning"),
    "dead": ("Container is unhealthy", "critical"),
    "restarting": ("Container is restarting", "warning"),
}


def evaluate_health(docker_status: Optional[str]) -> HealthStatus:
    """Maps a real Docker container status to a HealthStatus."""
    if docker_status is None:
        return HealthStatus.CRITICAL  # container is gone entirely
    return DOCKER_STATUS_TO_HEALTH.get(docker_status, HealthStatus.CRITICAL)


def run_health_check(db: Session, monitoring_interval_seconds: int = 30) -> List[Deployment]:
    """
    Iterates all deployments, inspects each one's real Docker container via
    docker_service, recalculates health_status/status/current_config, and
    triggers notifications on meaningful state changes.

    `monitoring_interval_seconds` is accepted for backward compatibility with
    the scheduler/settings, but heartbeat timing is no longer used to derive
    health — actual container state is authoritative.
    """
    deployments = db.query(Deployment).all()
    changed = []

    for deployment in deployments:
        if not deployment.container_id:
            # Legacy/simulated deployment with no real container backing it.
            continue

        previous_health = deployment.health_status
        previous_docker_status = deployment.last_docker_status

        info = docker_service.inspect_container(deployment.container_id)
        docker_status = info["status"] if info else None
        new_health = evaluate_health(docker_status)

        deployment.last_checked = datetime.utcnow()
        deployment.last_docker_status = docker_status
        deployment.status = (
            DeploymentStatus.RUNNING if docker_status == "running" else DeploymentStatus.STOPPED
        )

        # Refresh current_config with live container facts — this is what
        # powers the Configuration Drift check against desired_config.
        if info:
            deployment.current_config = {
                "docker_image": info["image"],
                "host_port": info["host_port"],
                "container_port": info["container_port"],
            }

        if new_health != previous_health:
            deployment.health_status = new_health
            changed.append(deployment)

            tenant = deployment.tenant
            if tenant and not tenant.maintenance_mode and new_health in (
                HealthStatus.WARNING, HealthStatus.CRITICAL
            ):
                notification_service.create_and_dispatch(
                    db,
                    tenant_id=deployment.tenant_id,
                    title=f"Deployment health: {new_health.value.upper()}",
                    message=f"Deployment '{deployment.name}' changed to {new_health.value} "
                            f"(container status: {docker_status or 'not found'}).",
                    severity=new_health.value,
                )
            audit_service.record_action(
                db, action="DEPLOYMENT_HEALTH_CHANGED", tenant_id=deployment.tenant_id,
                details=f"'{deployment.name}' health: {previous_health.value} -> {new_health.value}",
            )

        if docker_status != previous_docker_status:
            _notify_container_event(db, deployment, previous_docker_status, docker_status)

    db.commit()
    return changed


def _notify_container_event(
    db: Session, deployment: Deployment, previous_status: Optional[str], new_status: Optional[str]
) -> None:
    """Fires a dedicated notification for exit / restart / removal / unhealthy events."""
    tenant = deployment.tenant
    if tenant and tenant.maintenance_mode:
        return

    if new_status is None and previous_status is not None:
        notification_service.create_and_dispatch(
            db, tenant_id=deployment.tenant_id,
            title="Container removed",
            message=f"Container for deployment '{deployment.name}' was removed outside the platform.",
            severity="critical",
        )
        audit_service.record_action(
            db, action="CONTAINER_REMOVED", tenant_id=deployment.tenant_id,
            details=f"Container for '{deployment.name}' no longer exists.",
        )
        return

    if new_status in CONTAINER_EVENT_NOTIFICATIONS:
        title, severity = CONTAINER_EVENT_NOTIFICATIONS[new_status]
        notification_service.create_and_dispatch(
            db, tenant_id=deployment.tenant_id,
            title=title,
            message=f"Deployment '{deployment.name}' container is now '{new_status}'.",
            severity=severity,
        )
        audit_service.record_action(
            db, action="CONTAINER_STATE_CHANGED", tenant_id=deployment.tenant_id,
            details=f"'{deployment.name}' container: {previous_status or 'unknown'} -> {new_status}",
        )
