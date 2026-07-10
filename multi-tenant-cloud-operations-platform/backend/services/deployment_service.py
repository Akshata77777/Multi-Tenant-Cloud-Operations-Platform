"""
Deployment service — CRUD operations for deployments within a tenant.
"""
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from typing import List, Optional
from datetime import datetime

from models.deployment import Deployment, DeploymentStatus, HealthStatus
from schemas.deployment_schema import DeploymentCreate, DeploymentUpdate
from services import audit_service, docker_service


def create_deployment(db: Session, data: DeploymentCreate, user_id: str) -> Deployment:
    """
    Creates the deployment record AND a real Docker container backing it.
    The container is created first (via the service layer); if that fails,
    no half-created deployment row is left behind.
    """
    payload = data.model_dump()
    desired_config = {
        "docker_image": payload["docker_image"],
        "host_port": payload["host_port"],
        "container_port": payload["container_port"],
    }

    deployment = Deployment(**payload, desired_config=desired_config, current_config=desired_config)
    db.add(deployment)
    db.flush()  # assigns deployment.id without committing, so it can label the container

    try:
        container_info = docker_service.create_container(
            deployment_name=deployment.name,
            deployment_id=deployment.id,
            image=deployment.docker_image,
            host_port=deployment.host_port,
            container_port=deployment.container_port,
        )
    except HTTPException:
        db.rollback()
        raise

    deployment.container_id = container_info["container_id"]
    deployment.last_docker_status = container_info["status"]
    deployment.status = (
        DeploymentStatus.RUNNING if container_info["status"] == "running" else DeploymentStatus.STOPPED
    )
    deployment.health_status = (
        HealthStatus.HEALTHY if container_info["status"] == "running" else HealthStatus.WARNING
    )

    db.commit()
    db.refresh(deployment)

    audit_service.record_action(
        db, action="DEPLOYMENT_CREATED", user_id=user_id, tenant_id=deployment.tenant_id,
        details=f"Deployment '{deployment.name}' created "
                f"(image={deployment.docker_image}, container={container_info['container_name']}, "
                f"port {deployment.host_port}->{deployment.container_port})",
    )
    return deployment


def get_deployment(db: Session, deployment_id: str) -> Deployment:
    deployment = db.query(Deployment).filter(Deployment.id == deployment_id).first()
    if not deployment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Deployment not found")
    return deployment


def list_deployments(
    db: Session, tenant_id: Optional[str] = None, search: Optional[str] = None,
    skip: int = 0, limit: int = 100,
) -> List[Deployment]:
    query = db.query(Deployment)
    if tenant_id:
        query = query.filter(Deployment.tenant_id == tenant_id)
    if search:
        query = query.filter(Deployment.name.ilike(f"%{search}%"))
    return query.order_by(Deployment.created_at.desc()).offset(skip).limit(limit).all()


def update_deployment(db: Session, deployment_id: str, data: DeploymentUpdate, user_id: str) -> Deployment:
    """
    Updates the deployment record. If docker_image/host_port/container_port
    changed, the old container is removed and a fresh one is created to match
    (per spec: "If image changes: Recreate container").
    """
    deployment = get_deployment(db, deployment_id)
    update_data = data.model_dump(exclude_unset=True)

    docker_fields_changed = any(
        field in update_data and update_data[field] != getattr(deployment, field)
        for field in ("docker_image", "host_port", "container_port")
    )

    for field, value in update_data.items():
        setattr(deployment, field, value)

    if docker_fields_changed:
        container_info = docker_service.recreate_container(
            deployment_name=deployment.name,
            deployment_id=deployment.id,
            old_container_id=deployment.container_id,
            image=deployment.docker_image,
            host_port=deployment.host_port,
            container_port=deployment.container_port,
        )
        deployment.container_id = container_info["container_id"]
        deployment.last_docker_status = container_info["status"]
        deployment.status = (
            DeploymentStatus.RUNNING if container_info["status"] == "running" else DeploymentStatus.STOPPED
        )
        deployment.desired_config = {
            "docker_image": deployment.docker_image,
            "host_port": deployment.host_port,
            "container_port": deployment.container_port,
        }
        deployment.current_config = deployment.desired_config

    deployment.last_checked = datetime.utcnow()
    db.commit()
    db.refresh(deployment)

    audit_service.record_action(
        db, action="DEPLOYMENT_UPDATED", user_id=user_id, tenant_id=deployment.tenant_id,
        details=f"Deployment '{deployment.name}' updated"
                + (" (container recreated)" if docker_fields_changed else ""),
    )
    return deployment


def delete_deployment(db: Session, deployment_id: str, user_id: str) -> None:
    """Stops and removes the real Docker container, then deletes the DB record."""
    deployment = get_deployment(db, deployment_id)
    tenant_id = deployment.tenant_id
    name = deployment.name
    container_id = deployment.container_id

    if container_id:
        docker_service.remove_container(container_id)

    db.delete(deployment)
    db.commit()

    audit_service.record_action(
        db, action="DEPLOYMENT_DELETED", user_id=user_id, tenant_id=tenant_id,
        details=f"Deployment '{name}' deleted (container {container_id or 'n/a'} removed)",
    )


def heartbeat(db: Session, deployment_id: str) -> Deployment:
    """Simulate a deployment sending a heartbeat signal (used by health checks)."""
    deployment = get_deployment(db, deployment_id)
    deployment.last_heartbeat = datetime.utcnow()
    db.commit()
    db.refresh(deployment)
    return deployment
