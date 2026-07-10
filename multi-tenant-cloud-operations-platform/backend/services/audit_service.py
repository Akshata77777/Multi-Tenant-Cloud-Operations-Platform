"""
Audit service — records significant platform actions for compliance and traceability.
"""
from sqlalchemy.orm import Session
from models.audit_log import AuditLog
from typing import Optional, List


def record_action(
    db: Session,
    action: str,
    user_id: Optional[str] = None,
    tenant_id: Optional[str] = None,
    details: Optional[str] = None,
) -> AuditLog:
    log = AuditLog(action=action, user_id=user_id, tenant_id=tenant_id, details=details)
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


def get_logs(
    db: Session, tenant_id: Optional[str] = None, skip: int = 0, limit: int = 100
) -> List[AuditLog]:
    query = db.query(AuditLog).order_by(AuditLog.timestamp.desc())
    if tenant_id:
        query = query.filter(AuditLog.tenant_id == tenant_id)
    return query.offset(skip).limit(limit).all()
