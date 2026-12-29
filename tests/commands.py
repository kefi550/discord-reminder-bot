"""Run /remind subcommands without Discord. Use with the session_factory or bot fixture."""

import asyncio
from functools import partial
from types import SimpleNamespace
from unittest.mock import AsyncMock

from apscheduler.schedulers.asyncio import AsyncIOScheduler

import reminder_cog
import scheduler

OPTIONS = {
    "add": ("message", "type", "at", "time", "days", "day_of_month"),
    "edit": ("id", "message", "at", "time", "days", "day_of_month"),
    "list": (),
    "delete": ("id",),
}


async def invoke(command, guild_id=1, channel_id=1, bot=None, **options):
    """Run a subcommand and return the reply. Omitted options are None, as in Discord."""
    options = {**dict.fromkeys(OPTIONS[command]), **options}
    ctx = SimpleNamespace(guild_id=guild_id, channel_id=channel_id, respond=AsyncMock())
    cog = reminder_cog.ReminderCog(bot)
    await getattr(reminder_cog.ReminderCog, command).callback(cog, ctx, **options)
    ctx.respond.assert_awaited_once()
    reply = ctx.respond.call_args.args[0]
    if reply.startswith("❌"):
        assert ctx.respond.call_args.kwargs.get("ephemeral"), "errors must be visible only to the user"
    return reply


def run(command, guild_id=1, **options):
    return asyncio.run(invoke(command, guild_id, **options))


class FakeBot:
    """Stands in for the Discord connection. The scheduler it starts is a real one."""

    def __init__(self, runner):
        self.runner = runner
        self.posts = []  # (channel ID, text)

    def get_channel(self, channel_id):
        return SimpleNamespace(send=partial(self.send, channel_id))

    async def send(self, channel_id, text, **kwargs):
        self.posts.append((channel_id, text))

    def start(self):
        """Start with no jobs in memory, as a new process does, and return the registered jobs."""
        scheduler.scheduler = AsyncIOScheduler(timezone=scheduler.TZ)
        return self.connect()

    def connect(self):
        """Do what on_ready does, also after a reconnect."""
        async def on_ready():
            scheduler.start(self)
            # Read before the event loop runs again, when the scheduler drops jobs in the past
            return scheduler.scheduler.get_jobs()

        return self.runner.run(on_ready())

    def run(self, command, **options):
        return self.runner.run(invoke(command, bot=self, **options))

    def fire(self, job):
        """Run a job now instead of waiting for its time."""
        self.runner.run(job.func(*job.args, **job.kwargs))
