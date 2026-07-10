"""
Tenant management routes.
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import Optional, List

from database.session import get_db
from schemas.tenant_schema import TenantCreate, TenantUpdate, TenantResponse
from services import tenant_service
from auth.dependencies import get_current_user, require_roles
from models.user import User, UserRole

router = APIRouter(prefix="/api/tenants", tags=["Tenants"])


@router.post("", response_model=TenantResponse, status_code=201)
def create_tenant(
    payload: TenantCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.SYSTEM_ADMIN)),
):
    return tenant_service.create_tenant(db, payload, current_user.id)


@router.get("", response_model=List[TenantResponse])
def list_tenants(
    search: Optional[str] = Query(None),
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role == UserRole.TENANT_ADMIN:
        return tenant_service.list_tenants(db, search) if False else [
            tenant_service.get_tenant(db, current_user.tenant_id)
        ]
    return tenant_service.list_tenants(db, search, skip, limit)


@router.get("/{tenant_id}", response_model=TenantResponse)
def get_tenant(
    tenant_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return tenant_service.get_tenant(db, tenant_id)


@router.put("/{tenant_id}", response_model=TenantResponse)
def update_tenant(
    tenant_id: str,
    payload: TenantUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.SYSTEM_ADMIN, UserRole.TENANT_ADMIN)),
):
    return tenant_service.update_tenant(db, tenant_id, payload, current_user.id)


@router.delete("/{tenant_id}", status_code=204)
def delete_tenant(
    tenant_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.SYSTEM_ADMIN)),
):
    tenant_service.delete_tenant(db, tenant_id, current_user.id)


@router.patch("/{tenant_id}/maintenance", response_model=TenantResponse)
def toggle_maintenance(
    tenant_id: str,
    enabled: bool,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.SYSTEM_ADMIN, UserRole.TENANT_ADMIN)),
):
    return tenant_service.set_maintenance_mode(db, tenant_id, enabled, current_user.id)
