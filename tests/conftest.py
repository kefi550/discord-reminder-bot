import asyncio
import os
import sys
from pathlib import Path

# Must be set before the modules read them at import time
os.environ["DATABASE_URL"] = "sqlite://"
for name in ("BOT_LANGUAGE", "TIMEZONE"):
    os.environ.pop(name, None)
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import pytest
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import db
import reminder_cog
import scheduler
from commands import FakeBot


@pytest.fixture
def session_factory(monkeypatch):
    """An empty in-memory database, and a scheduler without jobs that is not started."""
    engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
    db.Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    monkeypatch.setattr(db, "SessionLocal", factory)
    monkeypatch.setattr(scheduler, "scheduler", AsyncIOScheduler(timezone=scheduler.TZ))
    yield factory
    engine.dispose()


@pytest.fixture
def bot(session_factory):
    """A started bot. Its event loop lasts for the whole test, as the scheduler needs it."""
    with asyncio.Runner() as runner:
        bot = FakeBot(runner)
        bot.start()
        yield bot


@pytest.fixture
def use_zone(monkeypatch):
    def use(zone):
        monkeypatch.setattr(reminder_cog, "TZ", zone)
        monkeypatch.setattr(scheduler, "TZ", zone)

    return use
