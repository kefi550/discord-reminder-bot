import pytz
from datetime import datetime
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.date import DateTrigger

from messages import t
from tz import TZ

scheduler = AsyncIOScheduler(timezone=TZ)

# Still post a reminder that is late by up to 5 minutes, such as when the database is slow.
# The default of 1 second drops it.
MISFIRE_GRACE_SECONDS = 300

WEEKDAY_MAP = {"Mon": "mon", "Tue": "tue", "Wed": "wed", "Thu": "thu", "Fri": "fri", "Sat": "sat", "Sun": "sun"}


def start(bot):
    from db import get_session
    from models import Reminder

    # on_ready can fire again after a reconnect; start only once
    if scheduler.running:
        return
    scheduler.start()

    session = get_session()
    try:
        reminders = session.query(Reminder).all()
        for reminder in reminders:
            _register_job(bot, reminder)
    finally:
        session.close()


def _register_job(bot, reminder):
    job_id = f"reminder_{reminder.id}"

    if reminder.remind_at:
        # SQLite returns naive datetime; treat as UTC
        dt = reminder.remind_at
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=pytz.utc)
        remind_at = dt.astimezone(TZ)
        if remind_at > datetime.now(TZ):
            scheduler.add_job(
                _fire,
                trigger=DateTrigger(run_date=remind_at),
                args=[bot, reminder.id],
                id=job_id,
                replace_existing=True,
                misfire_grace_time=MISFIRE_GRACE_SECONDS,
            )
        return

    if not reminder.recurrence or not reminder.recurrence_time:
        return

    at = reminder.recurrence_time
    kwargs = {"hour": at.hour, "minute": at.minute, "second": 0}

    if reminder.recurrence == "daily":
        trigger = CronTrigger(**kwargs, timezone=TZ)
    elif reminder.recurrence.startswith("weekly:"):
        days = reminder.recurrence.split(":", 1)[1]
        day_of_week = ",".join(WEEKDAY_MAP[d.strip()] for d in days.split(",") if d.strip() in WEEKDAY_MAP)
        trigger = CronTrigger(day_of_week=day_of_week, **kwargs, timezone=TZ)
    elif reminder.recurrence.startswith("monthly:"):
        day = reminder.recurrence.split(":", 1)[1]
        trigger = CronTrigger(day=int(day), **kwargs, timezone=TZ)
    else:
        return

    scheduler.add_job(
        _fire,
        trigger=trigger,
        args=[bot, reminder.id],
        id=job_id,
        replace_existing=True,
        misfire_grace_time=MISFIRE_GRACE_SECONDS,
    )


def register(bot, reminder):
    _register_job(bot, reminder)


def remove(reminder_id: int):
    job_id = f"reminder_{reminder_id}"
    if scheduler.get_job(job_id):
        scheduler.remove_job(job_id)


async def _fire(bot, reminder_id: int):
    from db import get_session
    from models import Reminder

    session = get_session()
    try:
        reminder = session.get(Reminder, reminder_id)
        if not reminder:
            return

        channel = bot.get_channel(reminder.channel_id)
        if not channel:
            return

        await channel.send(t("notification", message=reminder.message))

        if reminder.remind_at:
            session.delete(reminder)
            session.commit()
    finally:
        session.close()
