"""
Analytics service — aggregates data for dashboard cards and Chart.js charts.
"""
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta

from models.tenant import Tenant
from models.deployment import Deployment, HealthStatus, DeploymentStatus
from models.notification import Notification
from models.audit_log import AuditLog


def get_dashboard_summary(db: Session) -> dict:
    total_tenants = db.query(func.count(Tenant.id)).scalar()
    total_deployments = db.query(func.count(Deployment.id)).scalar()

    healthy = db.query(func.count(Deployment.id)).filter(
        Deployment.health_status == HealthStatus.HEALTHY).scalar()
    warning = db.query(func.count(Deployment.id)).filter(
        Deployment.health_status == HealthStatus.WARNING).scalar()
    critical = db.query(func.count(Deployment.id)).filter(
        Deployment.health_status == HealthStatus.CRITICAL).scalar()

    active_alerts = db.query(func.count(Notification.id)).filter(
        Notification.is_read == False, Notification.severity.in_(["warning", "critical"])
    ).scalar()

    tenants_in_maintenance = db.query(func.count(Tenant.id)).filter(
        Tenant.maintenance_mode == True).scalar()

    recent_activity = (
        db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(10).all()
    )

    return {
        "total_tenants": total_tenants,
        "total_deployments": total_deployments,
        "healthy_deployments": healthy,
        "warning_deployments": warning,
        "critical_deployments": critical,
        "active_alerts": active_alerts,
        "tenants_in_maintenance": tenants_in_maintenance,
        "recent_activities": [
            {
                "action": log.action,
                "details": log.details,
                "timestamp": log.timestamp.isoformat(),
            }
            for log in recent_activity
        ],
    }


def get_trends(db: Session, days: int = 7) -> dict:
    """
    Returns simple day-bucketed trend data for deployments, health changes,
    and alerts over the last N days, for Chart.js line/bar charts.
    """
    since = datetime.utcnow() - timedelta(days=days)
    labels = [(since + timedelta(days=i)).strftime("%b %d") for i in range(days + 1)]

    deployment_trend = []
    health_trend = {"healthy": [], "warning": [], "critical": []}
    alert_trend = []

    for i in range(days + 1):
        day_start = since + timedelta(days=i)
        day_end = day_start + timedelta(days=1)

        deployment_count = db.query(func.count(Deployment.id)).filter(
            Deployment.created_at >= day_start, Deployment.created_at < day_end
        ).scalar()
        deployment_trend.append(deployment_count)

        for level in ["healthy", "warning", "critical"]:
            count = db.query(func.count(AuditLog.id)).filter(
                AuditLog.action == "DEPLOYMENT_HEALTH_CHANGED",
                AuditLog.timestamp >= day_start,
                AuditLog.timestamp < day_end,
                AuditLog.details.ilike(f"%-> {level}%"),
            ).scalar()
            health_trend[level].append(count)

        alert_count = db.query(func.count(Notification.id)).filter(
            Notification.created_at >= day_start, Notification.created_at < day_end,
            Notification.severity.in_(["warning", "critical"]),
        ).scalar()
        alert_trend.append(alert_count)

    return {
        "labels": labels,
        "deployment_trend": deployment_trend,
        "health_trend": health_trend,
        "alert_trend": alert_trend,
    }


def get_tenant_activity(db: Session) -> list:
    """Number of deployments per tenant, used for the analytics page."""
    results = (
        db.query(Tenant.name, func.count(Deployment.id))
        .join(Deployment, Deployment.tenant_id == Tenant.id, isouter=True)
        .group_by(Tenant.id)
        .all()
    )
    return [{"tenant": name, "deployment_count": count} for name, count in results]
