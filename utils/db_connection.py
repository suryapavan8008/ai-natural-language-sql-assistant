from functools import lru_cache
import logging

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

from config.config import settings

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    """Create and cache one SQLAlchemy engine for efficient connection reuse."""
    logger.info("Initializing SQLAlchemy engine for PostgreSQL")
    return create_engine(
        settings.database_url,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
        pool_recycle=1800,
        future=True,
    )
