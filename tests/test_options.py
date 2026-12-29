import pytest

from commands import run
from messages import t
from models import Reminder

VALID = {
    "once": {"at": "2h"},
    "daily": {"time": "09:00"},
    "weekly": {"time": "09:00", "days": "Mon,Wed"},
    "monthly": {"time": "09:00", "day_of_month": 15},
}
ALL = {"at": "3h", "time": "10:00", "days": "Fri", "day_of_month": 20}
UNUSABLE = [(type, name) for type in VALID for name in ALL if name not in VALID[type]]


def add(type, **options):
    return run("add", message="original", type=type, **{**VALID[type], **options})


def stored(factory):
    with factory() as session:
        return [(r.message, r.remind_at, r.recurrence, r.recurrence_time) for r in session.query(Reminder)]


@pytest.mark.parametrize("type, name", UNUSABLE)
def test_add_rejects_options_of_other_types(session_factory, type, name):
    assert f"`{name}` cannot be used with a `{type}`" in add(type, **{name: ALL[name]})
    assert stored(session_factory) == []


@pytest.mark.parametrize("type, name", UNUSABLE)
def test_edit_rejects_options_of_other_types_and_saves_nothing(session_factory, type, name):
    add(type)
    before = stored(session_factory)
    reply = run("edit", id=1, message="changed", **{name: ALL[name]})
    assert f"`{name}` cannot be used with a `{type}`" in reply
    assert stored(session_factory) == before


@pytest.mark.parametrize("type, name, error", [
    ("once", "at", "at_required"),
    ("daily", "time", "time_required"),
    ("weekly", "days", "days_required"),
    ("monthly", "day_of_month", "day_of_month_invalid"),
])
def test_add_requires_the_options_of_the_type(session_factory, type, name, error):
    assert add(type, **{name: None}) == t(error)
    assert stored(session_factory) == []


@pytest.mark.parametrize("type, schedule", [
    ("weekly", "Weekly on Mon,Wed at 09:00 UTC"),
    ("monthly", "Monthly on day 15 at 09:00 UTC"),
])
def test_reply_shows_the_schedule(session_factory, type, schedule):
    assert add(type) == f"✅ Reminder created\n**ID 1** | {schedule}\nMessage: original"


def test_edit_without_changes_is_an_error(session_factory):
    add("weekly")
    assert run("edit", id=1) == t("edit_nothing", type="weekly", usable="`message`, `time`, `days`")


def test_japanese_weekdays(session_factory):
    add("weekly", days="月,火,水, 木")
    assert stored(session_factory)[0][2] == "weekly:Mon,Tue,Wed,Thu"
    run("edit", id=1, days="金, 土,日")
    assert stored(session_factory)[0][2] == "weekly:Fri,Sat,Sun"


@pytest.mark.parametrize("time", ["24:00", "09:60", "0900"])
def test_time_out_of_range_is_an_error(session_factory, time):
    assert add("daily", time=time) == t("time_invalid")
    assert stored(session_factory) == []
    add("daily", time="23:59")
    before = stored(session_factory)
    assert run("edit", id=1, message="changed", time=time) == t("time_invalid")
    assert stored(session_factory) == before


@pytest.mark.parametrize("day", [0, -1, 29, 30, 31, 32])
def test_day_of_month_must_exist_in_every_month(session_factory, day):
    assert add("monthly", day_of_month=day) == t("day_of_month_invalid")
    assert stored(session_factory) == []
    add("monthly", day_of_month=28)
    before = stored(session_factory)
    assert run("edit", id=1, message="changed", day_of_month=day) == t("day_of_month_invalid")
    assert stored(session_factory) == before


def test_invalid_value_saves_nothing(session_factory):
    add("weekly")
    before = stored(session_factory)
    assert run("edit", id=1, message="changed", time="10:00", days="Mon,Xyz") == t("days_invalid", days="Xyz")
    assert stored(session_factory) == before
