"""
Pydantic schemas for Notification request/response validation.
"""
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from models.notification import NotificationSeverity


class NotificationCreate(BaseModel):
    tenant_id: Optional[str] = None
    title: str
    message: str
    severity: NotificationSeverity = NotificationSeverity.INFO


class NotificationResponse(BaseModel):
    id: str
    tenant_id: Optional[str] = None
    title: str
    message: str
    severity: NotificationSeverity
    is_read: bool
    email_sent: bool
    created_at: datetime

    class Config:
        from_attributes = True
