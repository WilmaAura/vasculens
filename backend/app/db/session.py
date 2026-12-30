"""SQLAlchemy 2.x engine, session management, and health probes."""

from collections.abc import Generator
from typing import Literal

from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

_settings = get_settings()

engine = create_engine(
    _settings.database_url,
    pool_pre_ping=True,
    future=True,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
    class_=Session,
)


def get_db() -> Generator[Session, None, None]:
    """Yield a database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_db_connection() -> Literal["connected", "disconnected"]:
    """Verify PostgreSQL connectivity via SELECT 1."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return "connected"
    except SQLAlchemyError:
        return "disconnected"


def count_active_models() -> int:
    """Return active model count from model_registry, or 0 if not yet migrated."""
    try:
        with engine.connect() as conn:
            table_exists = conn.execute(
                text("SELECT to_regclass('public.model_registry') IS NOT NULL")
            ).scalar()
            if not table_exists:
                return 0
            count = conn.execute(
                text("SELECT COUNT(*) FROM model_registry WHERE is_active = TRUE")
            ).scalar()
            return int(count or 0)
    except SQLAlchemyError:
        return 0
