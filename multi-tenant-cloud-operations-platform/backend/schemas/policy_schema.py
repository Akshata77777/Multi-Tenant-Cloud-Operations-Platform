"""
Pydantic schemas for Policy request/response validation.
"""
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from models.policy import PolicyType


class PolicyCreate(BaseModel):
    tenant_id: str
    policy_type: PolicyType = PolicyType.ALERT_ONLY
    description: Optional[str] = None


class PolicyUpdate(BaseModel):
    policy_type: Optional[PolicyType] = None
    description: Optional[str] = None


class PolicyResponse(BaseModel):
    id: str
    tenant_id: str
    policy_type: PolicyType
    description: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
