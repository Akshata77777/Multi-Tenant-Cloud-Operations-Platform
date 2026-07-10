"""
Deployment model — represents a single deployment belonging to a tenant,
including its running status, health, version, and configuration snapshot.
"""
import enum
import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, Enum, ForeignKey, JSON, Integer
from sqlalchemy.orm import relationship
from database.base import Base


class DeploymentStatus(str, enum.Enum):
    RUNNING = "running"
    STOPPED = "stopped"


class HealthStatus(str, enum.Enum):
    HEALTHY = "healthy"
    WARNING = "warning"
    CRITICAL = "critical"


class ConfigStatus(str, enum.Enum):
    CONSISTENT = "consistent"
    CONFIGURATION_CHANGED = "configuration_changed"


class Deployment(Base):
    __tablename__ = "deployments"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String(36), ForeignKey("tenants.id"), nullable=False)

    name = Column(String(150), nullable=False)
    environment = Column(String(50), nullable=False, default="production")
    version = Column(String(50), nullable=False, default="1.0.0")

    status = Column(Enum(DeploymentStatus), default=DeploymentStatus.RUNNING)
    health_status = Column(Enum(HealthStatus), default=HealthStatus.HEALTHY)

    # --- Real Docker container backing this deployment ---
    container_id = Column(String(100), nullable=True)
    docker_image = Column(String(255), nullable=True)
    host_port = Column(Integer, nullable=True)
    container_port = Column(Integer, nullable=True)
    # Raw Docker status as last observed by the scheduler/health check
    # (running / exited / paused / restarting / dead / created)
    last_docker_status = Column(String(50), nullable=True)

    # Configuration Consistency Check (secondary monitoring feature)
    desired_config = Column(JSON, default=dict)
    current_config = Column(JSON, default=dict)
    config_status = Column(Enum(ConfigStatus), default=ConfigStatus.CONSISTENT)

    last_heartbeat = Column(DateTime, default=datetime.utcnow)
    last_checked = Column(DateTime, default=datetime.utcnow)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    tenant = relationship("Tenant", back_populates="deployments")
