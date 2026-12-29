"""Time zone for input, schedules and display. Set TIMEZONE to choose it (default: UTC)."""

import os

import pytz


def load_timezone(name: str | None):
    try:
        return pytz.timezone(name or "UTC")
    except pytz.UnknownTimeZoneError:
        raise SystemExit(f"TIMEZONE must be an IANA time zone name such as Asia/Tokyo: {name!r}") from None


TZ = load_timezone(os.environ.get("TIMEZONE"))
