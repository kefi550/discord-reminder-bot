from datetime import datetime, time, timedelta
from types import SimpleNamespace

import pytest
import pytz

import reminder_cog
import scheduler
import tz
from models import Reminder

TOKYO = pytz.timezone("Asia/Tokyo")


def utc(*args):
    return datetime(*args, tzinfo=pytz.utc)


def test_load_timezone():
    assert tz.load_timezone(None).zone == "UTC"
    assert tz.load_timezone("").zone == "UTC"
    assert tz.load_timezone("Asia/Tokyo") is TOKYO
    with pytest.raises(SystemExit, match="TIMEZONE.*Mars/Base"):
        tz.load_timezone("Mars/Base")


@pytest.mark.parametrize("zone, expected", [
    (pytz.utc, utc(2030, 6, 10, 10)),
    (TOKYO, utc(2030, 6, 10, 1)),
])
def test_absolute_time_uses_zone(use_zone, zone, expected):
    use_zone(zone)
    assert reminder_cog._parse_at("2030/06/10 10:00") == expected
    assert reminder_cog._parse_at("2030-06-10 10:00") == expected


@pytest.mark.parametrize("at, delta", [
    ("30m", timedelta(minutes=30)), ("2h", timedelta(hours=2)), ("1d", timedelta(days=1)),
])
def test_relative_time(at, delta):
    before = datetime.now(pytz.utc)
    result = reminder_cog._parse_at(at)
    assert before + delta <= result <= datetime.now(pytz.utc) + delta


def test_invalid_and_past():
    assert reminder_cog._check_at("soon") == (None, "❌ `at` is not in a valid format")
    assert reminder_cog._check_at("2020/01/01 00:00") == (None, "❌ The date and time must be in the future")


@pytest.mark.parametrize("zone, once, daily", [
    (pytz.utc, "2027/06/10 01:00 UTC", "Daily at 07:05 UTC"),
    (TOKYO, "2027/06/10 10:00 JST", "Daily at 07:05 JST"),
])
def test_display(use_zone, zone, once, daily):
    use_zone(zone)
    # The database returns naive UTC
    assert once in reminder_cog._format_reminder(Reminder(id=1, message="m", remind_at=datetime(2027, 6, 10, 1)))
    assert daily in reminder_cog._format_reminder(
        Reminder(id=1, message="m", recurrence="daily", recurrence_time=time(7, 5)))


def test_every_accepted_zone_can_be_scheduled(use_zone, monkeypatch):
    # APScheduler reads other time zone data than pytz. Some systems lack old names such as US/Pacific.
    monkeypatch.setattr(scheduler.scheduler, "add_job", lambda *args, **kwargs: None)
    for name in pytz.all_timezones:
        use_zone(pytz.timezone(name))
        scheduler.register(None, SimpleNamespace(id=1, remind_at=None, recurrence="daily", recurrence_time=time(9)))
