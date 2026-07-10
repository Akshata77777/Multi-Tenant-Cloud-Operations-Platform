"""
Pydantic schemas for platform Settings.
"""
from pydantic import BaseModel
from typing import Optional


class SettingsUpdate(BaseModel):
    monitoring_interval_seconds: Optional[int] = None
    smtp_host: Optional[str] = None
    smtp_port: Optional[int] = None
    smtp_user: Optional[str] = None
    email_enabled: Optional[bool] = None
    in_app_notifications_enabled: Optional[bool] = None
    realtime_notifications_enabled: Optional[bool] = None


class SettingsResponse(BaseModel):
    id: str
    monitoring_interval_seconds: int
    smtp_host: Optional[str] = None
    smtp_port: Optional[int] = None
    smtp_user: Optional[str] = None
    email_enabled: bool
    in_app_notifications_enabled: bool
    realtime_notifications_enabled: bool

    class Config:
        from_attributes = True
