import os
from collections.abc import Mapping

from sqlalchemy import create_engine
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError
from sqlalchemy.orm import sessionmaker, DeclarativeBase


def database_url(env: Mapping[str, str]) -> URL:
    """Return DATABASE_URL, or a local SQLite file if it is not set."""
    try:
        url = make_url(env.get("DATABASE_URL") or "sqlite:///reminders.db")
    except (ArgumentError, ValueError):
        url = None
    if url is None or url.drivername not in ("sqlite", "mysql+pymysql"):
        # Do not show the value; it may contain a password
        raise SystemExit("DATABASE_URL must be a valid URL that starts with sqlite:// or mysql+pymysql://")
    return url


url = database_url(os.environ)
engine = create_engine(
    url,
    connect_args={"check_same_thread": False} if url.get_backend_name() == "sqlite" else {},
    # MySQL closes idle connections, so check each one before use
    pool_pre_ping=True,
)
SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    pass


def get_session():
    return SessionLocal()
