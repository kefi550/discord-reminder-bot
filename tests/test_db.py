import pytest

from db import database_url


@pytest.mark.parametrize("env", [{}, {"DATABASE_URL": ""}])
def test_defaults_to_sqlite(env):
    assert str(database_url(env)) == "sqlite:///reminders.db"


def test_sqlite():
    assert database_url({"DATABASE_URL": "sqlite:////data/x.db"}).database == "/data/x.db"


def test_mysql_with_escaped_password():
    url = database_url({"DATABASE_URL": "mysql+pymysql://bot:p%40ss%2Fw%3Ard@db.example:3306/reminders"})
    assert (url.host, url.port, url.username, url.password, url.database) == (
        "db.example", 3306, "bot", "p@ss/w:rd", "reminders",
    )


@pytest.mark.parametrize("url", [
    "mysql://bot:secret@db.example/reminders",
    "postgresql://bot:secret@db.example/reminders",
    "mysql+pymysql://bot:secret@db.example:port/reminders",
    "secret",
])
def test_unsupported_url_is_rejected_without_showing_it(url):
    with pytest.raises(SystemExit, match="DATABASE_URL must be") as e:
        database_url({"DATABASE_URL": url})
    assert "secret" not in str(e.value)
