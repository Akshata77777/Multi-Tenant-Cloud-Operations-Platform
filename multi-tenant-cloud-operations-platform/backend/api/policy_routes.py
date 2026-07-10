"""
Policy management routes.
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import Optional, List

from database.session import get_db
from schemas.policy_schema import PolicyCreate, PolicyUpdate, PolicyResponse
from services import policy_service
from auth.dependencies import require_roles, get_current_user
from models.user import User, UserRole

router = APIRouter(prefix="/api/policies", tags=["Policies"])


@router.post("", response_model=PolicyResponse, status_code=201)
def create_policy(
    payload: PolicyCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.SYSTEM_ADMIN)),
):
    return policy_service.create_policy(db, payload, current_user.id)


@router.get("", response_model=List[PolicyResponse])
def list_policies(
    tenant_id: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role == UserRole.TENANT_ADMIN:
        tenant_id = current_user.tenant_id
    return policy_service.list_policies(db, tenant_id)


@router.put("/{policy_id}", response_model=PolicyResponse)
def update_policy(
    policy_id: str,
    payload: PolicyUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.SYSTEM_ADMIN)),
):
    return policy_service.update_policy(db, policy_id, payload, current_user.id)
