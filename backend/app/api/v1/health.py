"""Health check endpoint (CONTRACTS.md 6.1)."""

from datetime import UTC, datetime

from fastapi import APIRouter

from app.core.config import get_settings
from app.db.session import check_db_connection, count_active_models
from app.schemas.common import HealthResponse, StorageBackendType

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse, response_model_by_alias=True)
def get_health() -> HealthResponse:
    """Return service health, database status, storage backend, and active model count."""
    settings = get_settings()
    db_status = check_db_connection()
    active_models = count_active_models() if db_status == "connected" else 0
    return HealthResponse(
        status="ok" if db_status == "connected" else "degraded",
        service="vasculens-api",
        version=settings.app_version,
        database=db_status,
        storage=StorageBackendType(settings.storage_backend),
        active_models_count=active_models,
        timestamp=datetime.now(UTC),
    )
