"""
Pydantic schemas for Deployment request/response validation.
"""
from datetime import datetime
from typing import Optional, Dict, Any

from pydantic import BaseModel, Field

from models.deployment import DeploymentStatus, HealthStatus, ConfigStatus


class DeploymentBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    environment: str = "production"
    version: str = "1.0.0"

    # Optional because older deployments may not have these values
    docker_image: Optional[str] = None
    host_port: Optional[int] = Field(None, ge=1, le=65535)
    container_port: Optional[int] = Field(None, ge=1, le=65535)

    


class DeploymentCreate(DeploymentBase):
    tenant_id: str

    # Required while creating a deployment
    docker_image: str = Field(
        ..., description="Docker image (e.g. nginx:latest)"
    )
    host_port: int = Field(..., ge=1, le=65535)
    container_port: int = Field(..., ge=1, le=65535)


class DeploymentUpdate(BaseModel):
    name: Optional[str] = None
    environment: Optional[str] = None
    version: Optional[str] = None
    status: Optional[DeploymentStatus] = None

    docker_image: Optional[str] = None
    host_port: Optional[int] = Field(None, ge=1, le=65535)
    container_port: Optional[int] = Field(None, ge=1, le=65535)

    current_config: Optional[Dict[str, Any]] = None


class DeploymentResponse(BaseModel):
    id: str
    tenant_id: str

    name: str
    environment: str
    version: str

    status: DeploymentStatus
    health_status: HealthStatus

    docker_image: Optional[str] = None
    host_port: Optional[int] = None
    container_port: Optional[int] = None

    container_id: Optional[str] = None
    last_docker_status: Optional[str] = None

    desired_config: Dict[str, Any]
    current_config: Dict[str, Any]
    config_status: ConfigStatus

    last_heartbeat: datetime
    last_checked: datetime
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True