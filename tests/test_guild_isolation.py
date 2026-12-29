from commands import run
from messages import t
from models import Reminder

# Made up, and larger than 32 bits like real IDs
GUILD_A, GUILD_B = 1_000_000_000_000_000_001, 1_000_000_000_000_000_002


def add(guild_id, message):
    return run("add", guild_id, message=message, type="daily", time="09:00")


def stored(factory):
    with factory() as session:
        return {r.id: (r.guild_id, r.message) for r in session.query(Reminder)}


def test_add_stores_the_server(session_factory):
    add(GUILD_A, "from a")
    add(GUILD_B, "from b")
    assert stored(session_factory) == {1: (GUILD_A, "from a"), 2: (GUILD_B, "from b")}


def test_list_shows_only_this_server(session_factory):
    add(GUILD_A, "from a")
    assert run("list", GUILD_B) == t("empty")
    add(GUILD_B, "from b")
    assert "from a" in run("list", GUILD_A)
    assert "from b" not in run("list", GUILD_A)


def test_other_servers_cannot_edit_or_delete(session_factory):
    add(GUILD_A, "from a")
    assert run("edit", GUILD_B, id=1, message="changed") == t("not_found", id=1)
    assert run("delete", GUILD_B, id=1) == t("not_found", id=1)
    assert stored(session_factory) == {1: (GUILD_A, "from a")}


def test_same_server_can_edit_and_delete(session_factory):
    add(GUILD_A, "from a")
    run("edit", GUILD_A, id=1, message="changed")
    assert stored(session_factory) == {1: (GUILD_A, "changed")}
    run("delete", GUILD_A, id=1)
    assert stored(session_factory) == {}


def test_deleted_id_is_used_again(session_factory):
    for message in ("one", "two", "three"):
        add(GUILD_A, message)
    run("delete", GUILD_A, id=2)
    add(GUILD_A, "new")
    assert stored(session_factory) == {1: (GUILD_A, "one"), 2: (GUILD_A, "new"), 3: (GUILD_A, "three")}
