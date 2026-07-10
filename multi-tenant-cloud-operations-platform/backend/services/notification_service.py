"""
Notification service — creates notifications and dispatches them via
in-app storage, email, and real-time WebSocket broadcast.
"""
import asyncio
from sqlalchemy.orm import Session
from typing import Optional, List

from models.notification import Notification
from models.tenant import Tenant
from utils.email_util import send_email
from utils.logger import get_logger

logger = get_logger(__name__)


def create_and_dispatch(
    db: Session,
    title: str,
    message: str,
    severity: str = "info",
    tenant_id: Optional[str] = None,
) -> Notification:
    notification = Notification(
        tenant_id=tenant_id, title=title, message=message, severity=severity
    )
    db.add(notification)
    db.commit()
    db.refresh(notification)

    # Real-time WebSocket broadcast (import here to avoid circular imports)
    from websocket.connection_manager import manager
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            asyncio.create_task(manager.broadcast({
                "type": "notification",
                "title": title,
                "message": message,
                "severity": severity,
                "tenant_id": tenant_id,
            }))
    except RuntimeError:
        logger.warning("No running event loop for WebSocket broadcast")

    # Email notification
    if tenant_id:
        tenant = db.query(Tenant).filter(Tenant.id == tenant_id).first()
        if tenant and tenant.contact_email:
            sent = send_email(tenant.contact_email, title, message)
            notification.email_sent = sent
            db.commit()

    return notification


def list_notifications(db: Session, tenant_id: Optional[str] = None, skip: int = 0, limit: int = 100) -> List[Notification]:
    query = db.query(Notification).order_by(Notification.created_at.desc())
    if tenant_id:
        query = query.filter(Notification.tenant_id == tenant_id)
    return query.offset(skip).limit(limit).all()


def mark_as_read(db: Session, notification_id: str) -> Notification:
    notification = db.query(Notification).filter(Notification.id == notification_id).first()
    if notification:
        notification.is_read = True
        db.commit()
        db.refresh(notification)
    return notification
