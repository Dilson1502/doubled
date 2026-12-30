"""Test the migrations on a database of their own, dropped at the end."""

from collections.abc import Iterator
import os
import pathlib

from alembic import command
from alembic import config
from alembic import script
import psycopg
import pytest
from sqlalchemy import engine

_CONFIG = pathlib.Path(__file__).parents[1] / "alembic.ini"
_DATABASE_URL = "DATABASE_URL"
_DATABASE = "migrations_test"
_DROP = f"DROP DATABASE IF EXISTS {_DATABASE} WITH (FORCE)"
_TABLES = {
    ("game", "ai_guesses"),
    ("game", "llm_calls"),
    ("game", "matches"),
    ("live", "guests"),
    ("live", "interviews"),
    ("live", "llm_reservations"),
    ("live", "rooms"),
    ("live", "seats"),
}
_ID = "00000000-0000-0000-0000-000000000001"
_FILL = f"""
    INSERT INTO live.guests VALUES ('{_ID}', 'c', 'es', now());
    INSERT INTO live.rooms (id, code, invite_hash, mode, lives, ais, expires_at)
        VALUES ('{_ID}', 'K7QX', 'i', 'group', 2, 1, now());
    INSERT INTO live.seats
        VALUES ('{_ID}', '{_ID}', '{_ID}', 'Nico', 'blue', true);
    INSERT INTO live.interviews VALUES ('{_ID}', '["a"]');
    INSERT INTO live.llm_reservations VALUES ('{_ID}', 40, 1, now());
"""

_needs_database = pytest.mark.skipif(
    _DATABASE_URL not in os.environ, reason="there is no database"
)


@pytest.fixture(name="alembic_config")
def _alembic_config() -> config.Config:
    """Read the configuration of Alembic.

    Returns:
        The configuration.
    """
    return config.Config(_CONFIG)


@pytest.fixture(name="connection")
def _connection(
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[psycopg.Connection]:
    """Create the database of the test and drop it at the end.

    Args:
        monkeypatch: Changes DATABASE_URL during the test.

    Yields:
        A connection to the database.
    """
    url = engine.make_url(os.environ[_DATABASE_URL])
    own_url = url.set(database=_DATABASE).render_as_string(hide_password=False)
    with psycopg.connect(os.environ[_DATABASE_URL], autocommit=True) as admin:
        admin.execute(_DROP)
        admin.execute(f"CREATE DATABASE {_DATABASE}")
        monkeypatch.setenv(_DATABASE_URL, own_url)
        with psycopg.connect(own_url, autocommit=True) as connection:
            yield connection
        admin.execute(_DROP)


def _list_tables(connection: psycopg.Connection) -> set[tuple[str, str]]:
    """List the tables of the game.

    Args:
        connection: Open connection.

    Returns:
        The schema and the name of each one.
    """
    rows = connection.execute(
        "SELECT schemaname, tablename FROM pg_tables"
        " WHERE schemaname IN ('live', 'game')"
    )
    return {(schema, name) for schema, name in rows}


def test_the_history_has_a_single_end(alembic_config: config.Config) -> None:
    history = script.ScriptDirectory.from_config(alembic_config)
    assert len(history.get_heads()) == 1


@_needs_database
def test_every_migration_can_be_applied_undone_and_repeated(
    alembic_config: config.Config, connection: psycopg.Connection
) -> None:
    command.upgrade(alembic_config, "head")
    assert _list_tables(connection) == _TABLES
    command.downgrade(alembic_config, "base")
    assert not _list_tables(connection)
    command.upgrade(alembic_config, "head")
    assert _list_tables(connection) == _TABLES


@_needs_database
def test_deleting_a_room_deletes_its_personal_data(
    alembic_config: config.Config, connection: psycopg.Connection
) -> None:
    command.upgrade(alembic_config, "head")
    connection.execute(_FILL)
    connection.execute("DELETE FROM live.rooms")
    for table in ("seats", "interviews", "llm_reservations"):
        rows = connection.execute(f"SELECT 1 FROM live.{table}").fetchall()
        assert not rows
