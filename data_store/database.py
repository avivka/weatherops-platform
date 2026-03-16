"""Data Store — Shared database layer with SQLAlchemy 1.3 patterns."""

from datetime import datetime
from typing import Optional

from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

from weatherops_common.config import DatabaseConfig

Base = declarative_base()
_engine = None
_Session = None


def init_engine(config: Optional[DatabaseConfig] = None):
    """Initialize the database engine and session factory."""
    global _engine, _Session
    if config is None:
        config = DatabaseConfig()
    _engine = create_engine(
        config.connection_url,
        pool_size=config.pool_size,
        pool_pre_ping=True,
    )
    _Session = sessionmaker(bind=_engine)
    return _engine


def get_session():
    """Get a new database session — caller must close it."""
    global _Session
    if _Session is None:
        init_engine()
    return _Session()


def get_engine():
    """Get the database engine."""
    global _engine
    if _engine is None:
        init_engine()
    return _engine


def create_all_tables():
    """Create all tables in the database."""
    engine = get_engine()
    Base.metadata.create_all(engine)
