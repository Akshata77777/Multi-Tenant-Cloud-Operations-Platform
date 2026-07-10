"""
Policy model — defines how a tenant's deployments react to health issues.
"""
import enum
import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, Enum, ForeignKey
from sqlalchemy.orm import relationship
from database.base import Base


class PolicyType(str, enum.Enum):
    ALERT_ONLY = "alert_only"
    MANUAL_APPROVAL = "manual_approval"
    AUTO_ACTION = "auto_action"


class Policy(Base):
    __tablename__ = "policies"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String(36), ForeignKey("tenants.id"), nullable=False)

    policy_type = Column(Enum(PolicyType), default=PolicyType.ALERT_ONLY)
    description = Column(String(255), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    tenant = relationship("Tenant", back_populates="policies")
