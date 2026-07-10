"""
Application entry point — wires up FastAPI, middleware, routes, DB init,
the background scheduler, and WebSocket support.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import SQLAlchemyError

from config import settings
from database.session import SessionLocal, init_db
from middleware.error_handler import (
    generic_exception_handler,
    sqlalchemy_exception_handler,
    validation_exception_handler,
)
from middleware.logging_middleware import LoggingMiddleware
from scheduler.health_scheduler import shutdown_scheduler, start_scheduler
from services import settings_service
from utils.logger import get_logger

from api import (
    analytics_routes,
    audit_routes,
    auth_routes,
    deployment_routes,
    monitoring_routes,
    notification_routes,
    policy_routes,
    settings_routes,
    tenant_routes,
    websocket_routes,
)

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting Multi-Tenant Cloud Operations Platform...")

    init_db()

    db = SessionLocal()
    try:
        settings_row = settings_service.get_settings_record(db)
        start_scheduler(settings_row.monitoring_interval_seconds)
    finally:
        db.close()

    yield

    shutdown_scheduler()
    logger.info("Application shutdown complete.")


app = FastAPI(
    title=settings.APP_NAME,
    description="A cloud-native platform for centrally managing and monitoring deployments across multiple tenants.",
    version="1.0.0",
    lifespan=lifespan,
)

# --------------------------------------------------------------------
# CORS Configuration
# --------------------------------------------------------------------

ALLOWED_ORIGINS = [
    "http://localhost",
    "http://localhost:80",
    "http://localhost:8080",
    "http://127.0.0.1",
    "http://127.0.0.1:80",
    "http://127.0.0.1:8080",
]

# Merge any origins from config (optional)
try:
    if settings.ALLOWED_ORIGINS:
        for origin in settings.ALLOWED_ORIGINS:
            if origin not in ALLOWED_ORIGINS:
                ALLOWED_ORIGINS.append(origin)
except Exception:
    pass

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --------------------------------------------------------------------
# Request logging
# --------------------------------------------------------------------

app.add_middleware(LoggingMiddleware)

# --------------------------------------------------------------------
# Exception handlers
# --------------------------------------------------------------------

app.add_exception_handler(
    RequestValidationError,
    validation_exception_handler,
)

app.add_exception_handler(
    SQLAlchemyError,
    sqlalchemy_exception_handler,
)

app.add_exception_handler(
    Exception,
    generic_exception_handler,
)

# --------------------------------------------------------------------
# API Routes
# --------------------------------------------------------------------

app.include_router(auth_routes.router)
app.include_router(tenant_routes.router)
app.include_router(deployment_routes.router)
app.include_router(monitoring_routes.router)
app.include_router(policy_routes.router)
app.include_router(notification_routes.router)
app.include_router(audit_routes.router)
app.include_router(analytics_routes.router)
app.include_router(settings_routes.router)
app.include_router(websocket_routes.router)


@app.get("/", tags=["Health"])
def root():
    return {
        "message": settings.APP_NAME,
        "status": "running",
    }


@app.get("/api/health", tags=["Health"])
def health_check():
    return {
        "status": "ok",
    }