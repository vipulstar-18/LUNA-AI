from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pytest

from app.config import get_settings
from app.storage.database import get_connection, get_database_path, initialize_database, json_dumps, json_loads
from app.storage.migrations import REQUIRED_TABLES


@pytest.fixture(autouse=True)
def clear_settings_cache_after_test():
    yield
    get_settings.cache_clear()


def test_database_path_comes_from_environment(monkeypatch, tmp_path):
    database_path = tmp_path / "env-luna.sqlite3"
    monkeypatch.setenv("LUNA_DATABASE_PATH", str(database_path))
    get_settings.cache_clear()

    assert get_database_path() == database_path

    initialized_path = initialize_database()
    assert initialized_path == database_path
    assert initialized_path.exists()


def test_initialize_database_creates_required_tables(tmp_path):
    database_path = tmp_path / "luna.sqlite3"
    initialize_database(database_path)

    with get_connection(database_path) as connection:
        table_names = {
            row["name"]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }

    assert set(REQUIRED_TABLES).issubset(table_names)


def test_get_connection_commits_and_returns_rows(tmp_path):
    database_path = tmp_path / "luna.sqlite3"

    with get_connection(database_path) as connection:
        connection.execute(
            """
            INSERT INTO permissions
            (id, subject_id, capability, status, scope_json, expires_at, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(uuid4()),
                "local-user",
                "memory.write",
                "ALLOWED",
                json_dumps({"device": "local"}),
                None,
                "2026-07-01T00:00:00Z",
                "2026-07-01T00:00:00Z",
            ),
        )

    with get_connection(database_path) as connection:
        row = connection.execute("SELECT * FROM permissions WHERE subject_id = ?", ("local-user",)).fetchone()

    assert row["capability"] == "memory.write"
    assert json_loads(row["scope_json"]) == {"device": "local"}


def test_get_connection_rolls_back_on_error(tmp_path):
    database_path = tmp_path / "luna.sqlite3"

    try:
        with get_connection(database_path) as connection:
            connection.execute(
                """
                INSERT INTO sync_events
                (id, device_id, event_type, payload_json, status, created_at, acknowledged_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(uuid4()),
                    "device-1",
                    "state.changed",
                    json_dumps({"ok": True}),
                    "pending",
                    "2026-07-01T00:00:00Z",
                    None,
                ),
            )
            raise RuntimeError("force rollback")
    except RuntimeError:
        pass

    with get_connection(database_path) as connection:
        count = connection.execute("SELECT COUNT(*) AS count FROM sync_events").fetchone()["count"]

    assert count == 0


def test_json_helpers_handle_common_storage_values():
    value = {
        "id": uuid4(),
        "created_at": datetime(2026, 7, 1, tzinfo=UTC),
        "path": Path("/tmp/luna"),
        "tags": {"local", "safe"},
    }

    dumped = json_dumps(value)
    loaded = json_loads(dumped)

    assert loaded["created_at"] == "2026-07-01T00:00:00Z"
    assert loaded["path"] == "/tmp/luna"
    assert loaded["tags"] == ["local", "safe"]
    assert json_loads("not json", default={}) == {}
