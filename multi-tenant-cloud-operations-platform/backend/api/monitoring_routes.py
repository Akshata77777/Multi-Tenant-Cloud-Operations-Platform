"""
Monitoring routes — health status and configuration consistency checks.
Config Consistency Check lives here as ONE endpoint among several monitoring
endpoints, per the project spec (not the primary feature).
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database.session import get_db
from services import health_service, config_check_service, deployment_service, settings_service
from auth.dependencies import get_current_user
from models.user import User

router = APIRouter(prefix="/api/monitoring", tags=["Monitoring"])


@router.post("/health-check/run")
def run_health_check(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    settings_row = settings_service.get_settings_record(db)
    changed = health_service.run_health_check(db, settings_row.monitoring_interval_seconds)
    return {"checked": True, "changed_count": len(changed)}


@router.get("/deployments/{deployment_id}/config-check")
def check_configuration(
    deployment_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    """Configuration Consistency Check — a single, minor monitoring feature."""
    deployment = deployment_service.get_deployment(db, deployment_id)
    status_result = config_check_service.check_configuration(db, deployment)
    return {
        "deployment_id": deployment_id,
        "config_status": status_result.value,
        "desired_config": deployment.desired_config,
        "current_config": deployment.current_config,
    }


@router.post("/config-check/run")
def run_config_checks(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    config_check_service.run_config_checks(db)
    return {"checked": True}
