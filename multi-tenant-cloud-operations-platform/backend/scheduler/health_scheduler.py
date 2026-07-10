"""
Background scheduler — periodically runs health checks and configuration
consistency checks using APScheduler, honoring the configured monitoring interval.
"""
from apscheduler.schedulers.background import BackgroundScheduler
from database.session import SessionLocal
from services import health_service, config_check_service, settings_service
from utils.logger import get_logger

logger = get_logger(__name__)
scheduler = BackgroundScheduler()


def scheduled_health_check():
    db = SessionLocal()
    try:
        settings_row = settings_service.get_settings_record(db)
        changed = health_service.run_health_check(db, settings_row.monitoring_interval_seconds)
        config_check_service.run_config_checks(db)
        if changed:
            logger.info(f"Health check completed. {len(changed)} deployment(s) changed status.")
    except Exception as exc:
        logger.error(f"Scheduled health check failed: {exc}")
    finally:
        db.close()


def start_scheduler(interval_seconds: int = 30):
    if not scheduler.running:
        scheduler.add_job(
            scheduled_health_check,
            "interval",
            seconds=interval_seconds,
            id="health_check_job",
            replace_existing=True,
        )
        scheduler.start()
        logger.info(f"Scheduler started. Running health checks every {interval_seconds}s.")


def shutdown_scheduler():
    if scheduler.running:
        scheduler.shutdown()
        logger.info("Scheduler shut down.")
