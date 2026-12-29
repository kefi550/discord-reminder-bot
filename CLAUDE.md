# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Discord reminder bot in Python (Pycord, SQLAlchemy, APScheduler). See `README.md` for setup, commands and environment variables.

## Commands

```bash
uv run pytest
uv run src/main.py   # reads .env; use a development bot token
```

## Architecture

The source is in `src/`.

- `main.py`: entry point. Checks the settings, creates missing tables, starts the bot
- `reminder_cog.py`: `/remind` slash commands
- `scheduler.py`: registers APScheduler jobs and posts the reminders
- `models.py`, `db.py`: `Reminder` table and connection settings
- `messages.py`: user-facing text
- `tz.py`: `TIMEZONE` setting

Data flow:

1. `/remind add` validates the input, writes a row, then registers a job.
2. The job reads the row again when it fires and posts to the channel. A one-time reminder is then deleted.
3. At startup every row is read and its job registered. One-time reminders already past are skipped.

## Rules

- Write code comments in English.
- Put every user-facing string in `messages.py`, in both `en` and `ja`.
- Use `TZ` from `tz.py`; never hard-code a time zone. Show the time zone in responses.
- `remind_at` is stored in UTC, and SQLite and MySQL return it without tzinfo. `recurrence_time`, weekdays and days of the month are local values without a zone.
- Code must work on both SQLite and MySQL.
- `pyproject.toml` lists the direct dependencies and `uv.lock` fixes every version. Change them with `uv add` or `uv lock --upgrade`.
