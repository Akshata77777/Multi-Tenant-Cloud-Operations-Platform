"""
Configuration Consistency Check service.

NOTE: This is intentionally a SINGLE, minor feature within Deployment Monitoring.
It performs a straightforward dict comparison between desired and current
configuration and flags whether they match.
"""
from sqlalchemy.orm import Session
from models.deployment import Deployment, ConfigStatus
from services import audit_service


def check_configuration(db: Session, deployment: Deployment) -> ConfigStatus:
    is_consistent = deployment.desired_config == deployment.current_config
    new_status = ConfigStatus.CONSISTENT if is_consistent else ConfigStatus.CONFIGURATION_CHANGED

    if new_status != deployment.config_status:
        deployment.config_status = new_status
        db.commit()
        db.refresh(deployment)

    return new_status


def run_config_checks(db: Session):
    """Runs config consistency check across all deployments (called by scheduler)."""
    deployments = db.query(Deployment).all()
    for deployment in deployments:
        check_configuration(db, deployment)
