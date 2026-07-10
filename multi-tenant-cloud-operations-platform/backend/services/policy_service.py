"""
Policy service — manages per-tenant deployment policies.
"""
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from typing import List, Optional

from models.policy import Policy
from schemas.policy_schema import PolicyCreate, PolicyUpdate
from services import audit_service


def create_policy(db: Session, data: PolicyCreate, user_id: str) -> Policy:
    policy = Policy(**data.model_dump())
    db.add(policy)
    db.commit()
    db.refresh(policy)

    audit_service.record_action(
        db, action="POLICY_CHANGED", user_id=user_id, tenant_id=policy.tenant_id,
        details=f"Policy created: {policy.policy_type.value}",
    )
    return policy


def list_policies(db: Session, tenant_id: Optional[str] = None) -> List[Policy]:
    query = db.query(Policy)
    if tenant_id:
        query = query.filter(Policy.tenant_id == tenant_id)
    return query.all()


def update_policy(db: Session, policy_id: str, data: PolicyUpdate, user_id: str) -> Policy:
    policy = db.query(Policy).filter(Policy.id == policy_id).first()
    if not policy:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Policy not found")

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(policy, field, value)
    db.commit()
    db.refresh(policy)

    audit_service.record_action(
        db, action="POLICY_CHANGED", user_id=user_id, tenant_id=policy.tenant_id,
        details=f"Policy updated: {policy.policy_type.value}",
    )
    return policy
