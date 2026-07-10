"""
Notification routes — list, create, mark-as-read.
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import Optional, List

from database.session import get_db
from schemas.notification_schema import NotificationCreate, NotificationResponse
from services import notification_service
from auth.dependencies import get_current_user, require_roles
from models.user import User, UserRole

router = APIRouter(prefix="/api/notifications", tags=["Notifications"])


@router.get("", response_model=List[NotificationResponse])
def list_notifications(
    tenant_id: Optional[str] = Query(None),
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role == UserRole.TENANT_ADMIN:
        tenant_id = current_user.tenant_id
    return notification_service.list_notifications(db, tenant_id, skip, limit)


@router.post("", response_model=NotificationResponse, status_code=201)
def create_notification(
    payload: NotificationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.SYSTEM_ADMIN)),
):
    return notification_service.create_and_dispatch(
        db, payload.title, payload.message, payload.severity.value, payload.tenant_id
    )


@router.patch("/{notification_id}/read", response_model=NotificationResponse)
def mark_read(
    notification_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return notification_service.mark_as_read(db, notification_id)
