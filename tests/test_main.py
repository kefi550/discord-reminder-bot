"""Start main.py as a user would, without connecting to Discord."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SRC = Path(__file__).parent.parent / "src"

# Runs main.py up to bot.run, then does what Discord would trigger
START = """
import asyncio, datetime, json, runpy
import discord

def run(bot, token):
    import db, models, scheduler
    with db.get_session() as session:
        session.add(models.Reminder(id=1, guild_id=1, channel_id=1, message="m",
                                    recurrence="daily", recurrence_time=datetime.time(9)))
        session.commit()
    asyncio.run(bot.on_ready())
    print(json.dumps({
        "commands": {c.name: c.guild_ids for c in bot.pending_application_commands},
        "jobs": [job.id for job in scheduler.scheduler.get_jobs()],
    }))

discord.Bot.run = run
runpy.run_path("main.py")
"""


def start(tmp_path, env, script="main.py"):
    # Run a copy, so that load_dotenv does not find a developer's .env
    for path in SRC.glob("*.py"):
        shutil.copy(path, tmp_path)
    merged = {k: v for k, v in {**os.environ, **env}.items() if v is not None}
    return subprocess.run(
        [sys.executable, script], cwd=tmp_path, env=merged, capture_output=True, text=True, timeout=30)


def test_start_offers_commands_in_the_server_and_schedules_reminders(tmp_path):
    (tmp_path / "start.py").write_text(START)
    env = {"DISCORD_TOKEN": "x", "GUILD_ID": "123", "DATABASE_URL": "sqlite:///test.db"}
    result = start(tmp_path, env, "start.py")
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout.splitlines()[-1]) == {"commands": {"remind": [123]}, "jobs": ["reminder_1"]}


@pytest.mark.parametrize("env, message", [
    ({"DISCORD_TOKEN": ""}, "DISCORD_TOKEN is not set"),
    ({"DISCORD_TOKEN": "x", "GUILD_ID": None}, "GUILD_ID is not set"),
    ({"DISCORD_TOKEN": "x", "GUILD_ID": ""}, "GUILD_ID is not set"),
    ({"DISCORD_TOKEN": "x", "GUILD_ID": "your-guild-id"}, "GUILD_ID must be a numeric server ID"),
    ({"DISCORD_TOKEN": "x", "GUILD_ID": "1", "BOT_LANGUAGE": "fr"}, "BOT_LANGUAGE must be one of"),
    ({"DISCORD_TOKEN": "x", "GUILD_ID": "1", "TIMEZONE": "JP"}, "TIMEZONE must be an IANA"),
])
def test_configuration_errors_are_readable(tmp_path, env, message):
    result = start(tmp_path, env)
    assert result.returncode == 1
    assert message in result.stderr
    assert "Traceback" not in result.stderr
