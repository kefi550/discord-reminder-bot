"""From a /remind command to the post in the channel, with a real scheduler and database."""

import asyncio
from contextlib import suppress
from datetime import datetime, timedelta

import pytest
import pytz
from apscheduler.events import EVENT_JOB_EXECUTED, EVENT_JOB_MISSED

import scheduler
from models import Reminder

# Made up, and larger than 32 bits like real IDs
GUILD, CHANNEL = 1_000_000_000_000_000_001, 1_000_000_000_000_000_003
NOW = datetime(2027, 1, 1, tzinfo=pytz.utc)  # Friday

SCHEDULES = {
    "once": {"at": "2099/06/10 10:00"},
    "daily": {"time": "07:00"},
    "weekly": {"time": "07:00", "days": "Mon"},
    "monthly": {"time": "07:00", "day_of_month": 10},
}


@pytest.fixture(autouse=True)
def tokyo(use_zone):
    # Not UTC, so that a missing conversion shows
    use_zone(pytz.timezone("Asia/Tokyo"))


def add(bot, type="once", **options):
    reply = bot.run("add", guild_id=GUILD, channel_id=CHANNEL, message="stretch", type=type,
                    **{**SCHEDULES[type], **options})
    assert reply.startswith("✅")


def edit(bot, **options):
    assert bot.run("edit", guild_id=GUILD, id=1, **options).startswith("✅")


def job(id=1):
    return scheduler.scheduler.get_job(f"reminder_{id}")


def first_fire(job):
    """The first time after NOW at which the job fires, in UTC."""
    return f"{job.trigger.get_next_fire_time(None, NOW).astimezone(pytz.utc):%Y-%m-%d %H:%M}"


def stored_ids(factory):
    with factory() as session:
        return [id for id, in session.query(Reminder.id).order_by(Reminder.id)]


@pytest.mark.parametrize("type, expected, left", [
    ("once", "2099-06-10 01:00", []),
    ("daily", "2027-01-01 22:00", [1]),
    ("weekly", "2027-01-03 22:00", [1]),  # Monday 07:00 in Tokyo
    ("monthly", "2027-01-09 22:00", [1]),
])
def test_added_reminder_is_posted_at_its_time(bot, session_factory, type, expected, left):
    add(bot, type)
    assert first_fire(job()) == expected
    assert bot.posts == []

    bot.fire(job())
    assert bot.posts == [(CHANNEL, "⏰ Reminder: stretch")]
    assert stored_ids(session_factory) == left, "only one-time reminders are deleted after the post"


@pytest.mark.parametrize("type, change, expected", [
    ("once", {"at": "2099/06/11 12:00"}, "2099-06-11 03:00"),
    ("daily", {"time": "08:30"}, "2027-01-01 23:30"),
    ("weekly", {"time": "08:30"}, "2027-01-03 23:30"),
    ("weekly", {"days": "Tue"}, "2027-01-04 22:00"),
    ("monthly", {"time": "08:30"}, "2027-01-09 23:30"),
    ("monthly", {"day_of_month": 20}, "2027-01-19 22:00"),
])
def test_edited_schedule_replaces_the_old_one(bot, type, change, expected):
    add(bot, type)
    edit(bot, **change)
    assert [first_fire(j) for j in scheduler.scheduler.get_jobs()] == [expected]


def test_edited_message_is_posted(bot):
    add(bot)
    edit(bot, message="drink water")
    bot.fire(job())
    assert bot.posts == [(CHANNEL, "⏰ Reminder: drink water")]


def test_deleted_reminder_is_not_posted(bot):
    add(bot)
    old_job = job()
    bot.run("delete", guild_id=GUILD, id=1)
    assert job() is None
    # Even if it was already about to fire
    bot.fire(old_job)
    assert bot.posts == []


def test_restart_schedules_stored_reminders_except_past_ones(bot, session_factory):
    for type in SCHEDULES:
        add(bot, type)
    with session_factory() as session:
        session.add(Reminder(id=5, guild_id=GUILD, channel_id=CHANNEL, message="past",
                             remind_at=datetime(2020, 1, 1)))
        session.commit()

    assert {j.id: first_fire(j) for j in bot.start()} == {
        "reminder_1": "2099-06-10 01:00",
        "reminder_2": "2027-01-01 22:00",
        "reminder_3": "2027-01-03 22:00",
        "reminder_4": "2027-01-09 22:00",
    }
    bot.fire(job(1))
    assert bot.posts == [(CHANNEL, "⏰ Reminder: stretch")]


def test_reconnect_does_not_start_the_scheduler_again(bot):
    add(bot)
    assert [j.id for j in bot.connect()] == ["reminder_1"]


def test_one_time_reminder_is_kept_if_the_channel_is_not_found(bot, session_factory):
    add(bot)
    bot.get_channel = lambda channel_id: None
    bot.fire(job())
    assert stored_ids(session_factory) == [1]


def test_one_time_reminder_is_kept_if_the_post_fails(bot, session_factory):
    async def fail(*args, **kwargs):
        raise ConnectionError

    add(bot)
    bot.send = fail
    with suppress(ConnectionError):
        bot.fire(job())
    assert stored_ids(session_factory) == [1]


@pytest.mark.parametrize("type", ["once", "daily"])
@pytest.mark.parametrize("minutes_late, posts", [(4, [(CHANNEL, "⏰ Reminder: stretch")]), (6, [])])
def test_late_reminder_is_posted_within_five_minutes(bot, type, minutes_late, posts):
    async def let_the_scheduler_run_it():
        done = asyncio.Event()
        scheduler.scheduler.add_listener(lambda event: done.set(), EVENT_JOB_EXECUTED | EVENT_JOB_MISSED)
        job().modify(next_run_time=datetime.now(pytz.utc) - timedelta(minutes=minutes_late))
        await asyncio.wait_for(done.wait(), timeout=5)

    add(bot, type)
    bot.runner.run(let_the_scheduler_run_it())
    assert bot.posts == posts
