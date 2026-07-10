"""
Settings service — manages the single-row global platform settings record.
"""
from sqlalchemy.orm import Session
from models.settings import SystemSettings
from schemas.settings_schema import SettingsUpdate


def get_settings_record(db: Session) -> SystemSettings:
    settings_row = db.query(SystemSettings).first()
    if not settings_row:
        settings_row = SystemSettings()
        db.add(settings_row)
        db.commit()
        db.refresh(settings_row)
    return settings_row


def update_settings(db: Session, data: SettingsUpdate) -> SystemSettings:
    settings_row = get_settings_record(db)
    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(settings_row, field, value)
    db.commit()
    db.refresh(settings_row)
    return settings_row
