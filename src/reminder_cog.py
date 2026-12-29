import re
from datetime import datetime, timedelta

import discord
import pytz
from discord import option
from discord.ext import commands

import scheduler as sched
from db import get_session
from messages import t
from models import Reminder
from tz import TZ

WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
JP_TO_EN_WEEKDAY = {"月": "Mon", "火": "Tue", "水": "Wed", "木": "Thu", "金": "Fri", "土": "Sat", "日": "Sun"}


# Options that each reminder type accepts, besides message
TYPE_OPTIONS = {
    "once": ("at",),
    "daily": ("time",),
    "weekly": ("time", "days"),
    "monthly": ("time", "day_of_month"),
}
# Discord counts a mention as its ID form, such as <@123456789012345678>
MAX_MESSAGE_LENGTH = 140
# Discord rejects longer posts
MAX_POST_LENGTH = 2000
# Later days do not exist in every month
MAX_DAY_OF_MONTH = 28


def _usable_options(type: str) -> str:
    return ", ".join(f"`{name}`" for name in ("message", *TYPE_OPTIONS[type]))


def _check_options(type: str, **options) -> str | None:
    """Return an error message if an option does not apply to the reminder type."""
    unusable = [f"`{name}`" for name, value in options.items() if value is not None and name not in TYPE_OPTIONS[type]]
    if unusable:
        return t("option_unusable", options=", ".join(unusable), type=type, usable=_usable_options(type))
    return None


def _normalize_weekday(day: str) -> str | None:
    """Convert Japanese or English weekday to canonical English form."""
    day = day.strip()
    if day in JP_TO_EN_WEEKDAY:
        return JP_TO_EN_WEEKDAY[day]
    if day in WEEKDAYS:
        return day
    return None


def _parse_days(days: str) -> tuple[str | None, str | None]:
    """Return ("Mon,Wed", None), or (None, error message)."""
    names = days.split(",")
    normalized = [_normalize_weekday(name) for name in names]
    invalid = [name.strip() for name, day in zip(names, normalized) if day is None]
    if invalid:
        return None, t("days_invalid", days=", ".join(invalid))
    return ",".join(day for day in WEEKDAYS if day in normalized), None


def _parse_at(at_str: str) -> datetime | None:
    """Parse absolute or relative time string into UTC datetime.

    Raises OverflowError if the time is after the year 9999 in UTC or in TZ.
    """
    at_str = at_str.strip()

    # relative: 30m, 2h, 1d
    m = re.fullmatch(r"(\d+)(m|h|d)", at_str)
    if m:
        value, unit = int(m.group(1)), m.group(2)
        delta = {"m": timedelta(minutes=value), "h": timedelta(hours=value), "d": timedelta(days=value)}[unit]
        dt = datetime.now(pytz.utc) + delta
        dt.astimezone(TZ)  # must be displayable, too
        return dt

    # absolute: 2026/06/10 10:00 or 2026-06-10 10:00
    for fmt in ("%Y/%m/%d %H:%M", "%Y-%m-%d %H:%M"):
        try:
            dt = datetime.strptime(at_str, fmt)
        except ValueError:
            continue
        return TZ.localize(dt).astimezone(pytz.utc)

    return None


def _check_at(at_str: str) -> tuple[datetime | None, str | None]:
    """Return (UTC datetime, None), or (None, error message)."""
    try:
        dt = _parse_at(at_str)
    except (OverflowError, ValueError):  # ValueError: too many digits for int()
        return None, t("at_too_far")
    if not dt:
        return None, t("at_invalid")
    if dt <= datetime.now(pytz.utc):
        return None, t("at_past")
    return dt, None


def _parse_time(time_str: str) -> tuple[int, int] | None:
    m = re.fullmatch(r"(\d{1,2}):(\d{2})", time_str.strip())
    if not m:
        return None
    h, minute = int(m.group(1)), int(m.group(2))
    if not (0 <= h <= 23 and 0 <= minute <= 59):
        return None
    return h, minute


def _next_id(session) -> int:
    existing = {r.id for r in session.query(Reminder.id).all()}
    i = 1
    while i in existing:
        i += 1
    return i


def _get_reminder(session, id: int, guild_id: int) -> Reminder | None:
    """Return the reminder only if it belongs to the given server."""
    return session.query(Reminder).filter_by(id=id, guild_id=guild_id).one_or_none()


def _as_utc(dt: datetime) -> datetime:
    """Ensure datetime is UTC-aware (SQLite returns naive UTC datetimes)."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=pytz.utc)
    return dt


def _format_reminder(r: Reminder) -> str:
    time_str = f"{r.recurrence_time:%H:%M} {datetime.now(TZ):%Z}" if r.recurrence_time else ""
    if r.remind_at:
        at = _as_utc(r.remind_at).astimezone(TZ).strftime("%Y/%m/%d %H:%M %Z")
        schedule_str = t("schedule_once", at=at)
    elif r.recurrence == "daily":
        schedule_str = t("schedule_daily", time=time_str)
    elif r.recurrence and r.recurrence.startswith("weekly:"):
        schedule_str = t("schedule_weekly", days=r.recurrence.split(":", 1)[1], time=time_str)
    elif r.recurrence and r.recurrence.startswith("monthly:"):
        schedule_str = t("schedule_monthly", day=r.recurrence.split(":", 1)[1], time=time_str)
    else:
        schedule_str = t("schedule_unknown")

    return t("reminder", id=r.id, schedule=schedule_str, message=r.message)


def _format_list(entries: list[str]) -> str:
    """Join as many entries as fit in one post, and count the rest."""
    text = "\n\n".join(entries)
    if len(text) <= MAX_POST_LENGTH:
        return text

    limit = MAX_POST_LENGTH - len("\n\n" + t("list_more", count=len(entries)))
    shown = length = 0
    for entry in entries:
        length += len(entry) + (2 if shown else 0)
        if length > limit:
            break
        shown += 1
    return "\n\n".join([*entries[:shown], t("list_more", count=len(entries) - shown)])


class ReminderCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    remind = discord.SlashCommandGroup("remind", t("cmd_group"))

    @remind.command(name="add", description=t("cmd_add"))
    @option("message", description=t("opt_message"), required=True, max_length=MAX_MESSAGE_LENGTH)
    @option("type", description=t("opt_type"), required=True, choices=["once", "daily", "weekly", "monthly"])
    @option("at", description=t("opt_at"), required=False, default=None)
    @option("time", description=t("opt_time"), required=False, default=None)
    @option("days", description=t("opt_days"), required=False, default=None)
    @option("day_of_month", description=t("opt_day_of_month"), required=False, default=None)
    async def add(self, ctx, message: str, type: str, at: str, time: str, days: str, day_of_month: int):
        remind_at = None
        recurrence = None
        recurrence_time = None

        error = _check_options(type, at=at, time=time, days=days, day_of_month=day_of_month)
        if error:
            await ctx.respond(error, ephemeral=True)
            return

        if type == "once":
            if not at:
                await ctx.respond(t("at_required"), ephemeral=True)
                return
            remind_at, error = _check_at(at)
            if error:
                await ctx.respond(error, ephemeral=True)
                return

        else:
            if not time:
                await ctx.respond(t("time_required"), ephemeral=True)
                return
            parsed = _parse_time(time)
            if not parsed:
                await ctx.respond(t("time_invalid"), ephemeral=True)
                return
            from datetime import time as dt_time
            recurrence_time = dt_time(parsed[0], parsed[1])

            if type == "daily":
                recurrence = "daily"
            elif type == "weekly":
                if not days:
                    await ctx.respond(t("days_required"), ephemeral=True)
                    return
                weekdays, error = _parse_days(days)
                if error:
                    await ctx.respond(error, ephemeral=True)
                    return
                recurrence = f"weekly:{weekdays}"
            elif type == "monthly":
                if day_of_month is None or not (1 <= day_of_month <= MAX_DAY_OF_MONTH):
                    await ctx.respond(t("day_of_month_invalid"), ephemeral=True)
                    return
                recurrence = f"monthly:{day_of_month}"

        session = get_session()
        try:
            reminder = Reminder(
                id=_next_id(session),
                guild_id=ctx.guild_id,
                channel_id=ctx.channel_id,
                message=message,
                remind_at=remind_at,
                recurrence=recurrence,
                recurrence_time=recurrence_time,
            )
            session.add(reminder)
            session.commit()
            session.refresh(reminder)
            sched.register(self.bot, reminder)
            await ctx.respond(t("created", reminder=_format_reminder(reminder)))
        finally:
            session.close()

    @remind.command(name="list", description=t("cmd_list"))
    async def list(self, ctx):
        session = get_session()
        try:
            reminders = session.query(Reminder).filter_by(guild_id=ctx.guild_id).order_by(Reminder.id).all()
            if not reminders:
                await ctx.respond(t("empty"))
                return
            await ctx.respond(_format_list([_format_reminder(r) for r in reminders]))
        finally:
            session.close()

    @remind.command(name="delete", description=t("cmd_delete"))
    @option("id", description=t("opt_delete_id"), required=True)
    async def delete(self, ctx, id: int):
        session = get_session()
        try:
            reminder = _get_reminder(session, id, ctx.guild_id)
            if not reminder:
                await ctx.respond(t("not_found", id=id), ephemeral=True)
                return
            session.delete(reminder)
            session.commit()
            sched.remove(id)
            await ctx.respond(t("deleted", id=id))
        finally:
            session.close()

    @remind.command(name="edit", description=t("cmd_edit"))
    @option("id", description=t("opt_edit_id"), required=True)
    @option("message", description=t("opt_new_message"), required=False, default=None,
            max_length=MAX_MESSAGE_LENGTH)
    @option("at", description=t("opt_new_at"), required=False, default=None)
    @option("time", description=t("opt_new_time"), required=False, default=None)
    @option("days", description=t("opt_new_days"), required=False, default=None)
    @option("day_of_month", description=t("opt_new_day_of_month"), required=False, default=None)
    async def edit(self, ctx, id: int, message: str, at: str, time: str, days: str, day_of_month: int):
        session = get_session()
        try:
            reminder = _get_reminder(session, id, ctx.guild_id)
            if not reminder:
                await ctx.respond(t("not_found", id=id), ephemeral=True)
                return

            type = "once" if reminder.remind_at else reminder.recurrence.split(":", 1)[0]
            options = {"at": at, "time": time, "days": days, "day_of_month": day_of_month}
            error = _check_options(type, **options)
            if not error and message is None and all(value is None for value in options.values()):
                error = t("edit_nothing", type=type, usable=_usable_options(type))
            if error:
                await ctx.respond(error, ephemeral=True)
                return

            # An error below returns before the commit, so nothing is saved
            if message is not None:
                reminder.message = message

            if at is not None:
                new_dt, error = _check_at(at)
                if error:
                    await ctx.respond(error, ephemeral=True)
                    return
                reminder.remind_at = new_dt

            if time is not None:
                parsed = _parse_time(time)
                if not parsed:
                    await ctx.respond(t("time_invalid"), ephemeral=True)
                    return
                from datetime import time as dt_time
                reminder.recurrence_time = dt_time(parsed[0], parsed[1])

            if days is not None:
                weekdays, error = _parse_days(days)
                if error:
                    await ctx.respond(error, ephemeral=True)
                    return
                reminder.recurrence = f"weekly:{weekdays}"

            if day_of_month is not None:
                if not (1 <= day_of_month <= MAX_DAY_OF_MONTH):
                    await ctx.respond(t("day_of_month_invalid"), ephemeral=True)
                    return
                reminder.recurrence = f"monthly:{day_of_month}"

            session.commit()
            session.refresh(reminder)
            sched.remove(id)
            sched.register(self.bot, reminder)
            await ctx.respond(t("updated", reminder=_format_reminder(reminder)))
        finally:
            session.close()


def setup(bot):
    bot.add_cog(ReminderCog(bot))
