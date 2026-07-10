"""
Audit log routes — read-only access to the audit trail.
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import Optional, List

from database.session import get_db
from schemas.audit_schema import AuditLogResponse
from services import audit_service
from auth.dependencies import get_current_user
from models.user import User, UserRole

router = APIRouter(prefix="/api/audit-logs", tags=["Audit Logs"])


@router.get("", response_model=List[AuditLogResponse])
def get_audit_logs(
    tenant_id: Optional[str] = Query(None),
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role == UserRole.TENANT_ADMIN:
        tenant_id = current_user.tenant_id
    return audit_service.get_logs(db, tenant_id, skip, limit)
