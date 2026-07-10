"""
Analytics and dashboard summary routes.
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from database.session import get_db
from services import analytics_service
from auth.dependencies import get_current_user
from models.user import User

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("/dashboard-summary")
def dashboard_summary(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return analytics_service.get_dashboard_summary(db)


@router.get("/trends")
def trends(
    days: int = Query(7, ge=1, le=90),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return analytics_service.get_trends(db, days)


@router.get("/tenant-activity")
def tenant_activity(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return analytics_service.get_tenant_activity(db)
