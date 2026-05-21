"""
database.py - Database Connection & Session Management
Sets up SQLAlchemy engine, session factory, and a Base class for models.
"""

from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from backend.config import settings

# ── Engine ────────────────────────────────────────────────────────────────────
# pool_pre_ping=True automatically reconnects on stale connections
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20
)

# ── Session Factory ───────────────────────────────────────────────────────────
# autocommit=False → explicit commits required (safer for transactions)
# autoflush=False  → manual flush control
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# ── Declarative Base ──────────────────────────────────────────────────────────
# All ORM models inherit from this Base
Base = declarative_base()


def get_db():
    """
    Dependency injected into FastAPI route handlers.
    Yields a database session and ensures it is closed after the request.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
