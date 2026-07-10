"""
Tenant service — CRUD operations and business rules for tenants.
"""
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from typing import List, Optional

from models.tenant import Tenant
from schemas.tenant_schema import TenantCreate, TenantUpdate
from services import audit_service


def create_tenant(db: Session, data: TenantCreate, user_id: str) -> Tenant:
    existing = db.query(Tenant).filter(Tenant.name == data.name).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Tenant name already exists")

    tenant = Tenant(**data.model_dump())
    db.add(tenant)
    db.commit()
    db.refresh(tenant)

    audit_service.record_action(
        db, action="TENANT_CREATED", user_id=user_id, tenant_id=tenant.id,
        details=f"Tenant '{tenant.name}' created",
    )
    return tenant


def get_tenant(db: Session, tenant_id: str) -> Tenant:
    tenant = db.query(Tenant).filter(Tenant.id == tenant_id).first()
    if not tenant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")
    return tenant


def list_tenants(db: Session, search: Optional[str] = None, skip: int = 0, limit: int = 100) -> List[Tenant]:
    query = db.query(Tenant)
    if search:
        query = query.filter(Tenant.name.ilike(f"%{search}%"))
    return query.order_by(Tenant.created_at.desc()).offset(skip).limit(limit).all()


def update_tenant(db: Session, tenant_id: str, data: TenantUpdate, user_id: str) -> Tenant:
    tenant = get_tenant(db, tenant_id)
    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(tenant, field, value)
    db.commit()
    db.refresh(tenant)

    audit_service.record_action(
        db, action="TENANT_UPDATED", user_id=user_id, tenant_id=tenant.id,
        details=f"Tenant '{tenant.name}' updated",
    )
    return tenant


def delete_tenant(db: Session, tenant_id: str, user_id: str) -> None:
    tenant = get_tenant(db, tenant_id)
    tenant_name = tenant.name
    db.delete(tenant)
    db.commit()

    audit_service.record_action(
        db, action="TENANT_DELETED", user_id=user_id, tenant_id=tenant_id,
        details=f"Tenant '{tenant_name}' deleted",
    )


def set_maintenance_mode(db: Session, tenant_id: str, enabled: bool, user_id: str) -> Tenant:
    tenant = get_tenant(db, tenant_id)
    tenant.maintenance_mode = enabled
    db.commit()
    db.refresh(tenant)

    audit_service.record_action(
        db, action="MAINTENANCE_MODE_CHANGED", user_id=user_id, tenant_id=tenant.id,
        details=f"Maintenance mode set to {enabled}",
    )
    return tenant
