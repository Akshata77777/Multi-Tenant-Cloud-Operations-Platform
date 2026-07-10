"""
Deployment CRUD routes.
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import Optional, List

from database.session import get_db
from schemas.deployment_schema import DeploymentCreate, DeploymentUpdate, DeploymentResponse
from services import deployment_service
from auth.dependencies import get_current_user, require_roles
from models.user import User, UserRole

router = APIRouter(prefix="/api/deployments", tags=["Deployments"])


@router.post("", response_model=DeploymentResponse, status_code=201)
def create_deployment(
    payload: DeploymentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.SYSTEM_ADMIN, UserRole.TENANT_ADMIN)),
):
    return deployment_service.create_deployment(db, payload, current_user.id)


@router.get("", response_model=List[DeploymentResponse])
def list_deployments(
    tenant_id: Optional[str] = None,
    search: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role == UserRole.TENANT_ADMIN:
        tenant_id = current_user.tenant_id
    return deployment_service.list_deployments(db, tenant_id, search, skip, limit)


@router.get("/{deployment_id}", response_model=DeploymentResponse)
def get_deployment(
    deployment_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return deployment_service.get_deployment(db, deployment_id)


@router.put("/{deployment_id}", response_model=DeploymentResponse)
def update_deployment(
    deployment_id: str,
    payload: DeploymentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.SYSTEM_ADMIN, UserRole.TENANT_ADMIN)),
):
    return deployment_service.update_deployment(db, deployment_id, payload, current_user.id)


@router.delete("/{deployment_id}", status_code=204)
def delete_deployment(
    deployment_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.SYSTEM_ADMIN)),
):
    deployment_service.delete_deployment(db, deployment_id, current_user.id)


@router.post("/{deployment_id}/heartbeat", response_model=DeploymentResponse)
def send_heartbeat(deployment_id: str, db: Session = Depends(get_db)):
    """Simulated endpoint a deployment agent would call periodically."""
    return deployment_service.heartbeat(db, deployment_id)
