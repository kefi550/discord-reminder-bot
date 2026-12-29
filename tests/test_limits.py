from datetime import datetime

import pytest
import pytz

import reminder_cog
from commands import run
from messages import t
from models import Reminder


def add(message="hello", **options):
    return run("add", message=message, **(options or {"type": "daily", "time": "09:00"}))


def stored(factory):
    with factory() as session:
        return session.query(Reminder).all()


@pytest.mark.parametrize("command", ["add", "edit"])
def test_discord_limits_the_message_length(command):
    subcommands = {c.name: c.to_dict() for c in reminder_cog.ReminderCog.remind.subcommands}
    message = next(o for o in subcommands[command]["options"] if o["name"] == "message")
    assert message["max_length"] == 140


@pytest.mark.parametrize("at", ["99999999d", "999999999999d", "9" * 5000 + "m", "10000/01/01 00:00"])
def test_at_out_of_range_is_an_error(session_factory, at):
    assert add(type="once", at=at) in (t("at_too_far"), t("at_invalid"))
    assert stored(session_factory) == []


@pytest.mark.parametrize("zone", ["Asia/Tokyo", "America/New_York"])
def test_last_hours_of_the_calendar_can_be_listed_or_are_rejected(session_factory, monkeypatch, zone):
    monkeypatch.setattr(reminder_cog, "TZ", pytz.timezone(zone))
    hours = int((datetime.max - datetime.now(pytz.utc).replace(tzinfo=None)).total_seconds() // 3600)
    for at in (f"{hours}h", f"{hours - 8}h", f"{hours - 10}h", "9999/12/31 23:59"):
        add(type="once", at=at)
        run("list")
    assert stored(session_factory)


def test_duplicate_days_are_merged_in_order(session_factory):
    add(type="weekly", time="09:00", days="水,Mon,Wed,月")
    assert stored(session_factory)[0].recurrence == "weekly:Mon,Wed"


def test_list_fits_in_one_post(session_factory):
    for _ in range(30):
        add("あ" * 140)
    reply = run("list")
    shown = reply.count("**ID")
    assert len(reply) <= 2000
    assert 0 < shown < 30
    assert reply.endswith(t("list_more", count=30 - shown))
    # one more entry would not have fitted
    assert len(reply) + len(reply.split("\n\n")[0]) + 2 > 2000


def test_short_list_is_complete(session_factory):
    for _ in range(5):
        add()
    reply = run("list")
    assert reply.count("**ID") == 5
    assert "more" not in reply


def test_list_with_an_oversized_old_reminder(session_factory):
    add("a" * 2500)
    assert run("list") == t("list_more", count=1)
