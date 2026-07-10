"""
Settings model — global platform settings (monitoring interval, email config).
Single-row table pattern: only one settings record is expected to exist.
"""
import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, Integer, Boolean
from database.base import Base


class SystemSettings(Base):
    __tablename__ = "settings"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))

    monitoring_interval_seconds = Column(Integer, default=30)

    smtp_host = Column(String(150), nullable=True)
    smtp_port = Column(Integer, nullable=True)
    smtp_user = Column(String(150), nullable=True)
    email_enabled = Column(Boolean, default=False)

    in_app_notifications_enabled = Column(Boolean, default=True)
    realtime_notifications_enabled = Column(Boolean, default=True)

    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
