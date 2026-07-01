from __future__ import annotations

import sqlite3


MIGRATIONS: tuple[str, ...] = (
    """
    PRAGMA journal_mode=WAL;
    PRAGMA foreign_keys=ON;

    CREATE TABLE IF NOT EXISTS audit_events (
        id TEXT PRIMARY KEY,
        event_type TEXT NOT NULL,
        actor_id TEXT,
        command_id TEXT,
        risk_level TEXT NOT NULL,
        payload_json TEXT NOT NULL,
        created_at TEXT NOT NULL
    );
    CREATE INDEX IF NOT EXISTS idx_audit_events_created_at ON audit_events(created_at);
    CREATE INDEX IF NOT EXISTS idx_audit_events_actor_id ON audit_events(actor_id);

    CREATE TABLE IF NOT EXISTS memories (
        id TEXT PRIMARY KEY,
        memory_type TEXT NOT NULL,
        content TEXT NOT NULL,
        user_id TEXT,
        importance REAL NOT NULL CHECK (importance >= 0.0 AND importance <= 1.0),
        metadata_json TEXT NOT NULL,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    );
    CREATE INDEX IF NOT EXISTS idx_memories_user_id ON memories(user_id);
    CREATE INDEX IF NOT EXISTS idx_memories_updated_at ON memories(updated_at);

    CREATE TABLE IF NOT EXISTS confirmations (
        id TEXT PRIMARY KEY,
        prompt TEXT NOT NULL,
        command_id TEXT,
        plan_step_id TEXT,
        risk_level TEXT NOT NULL,
        status TEXT NOT NULL,
        expires_at TEXT,
        metadata_json TEXT NOT NULL,
        created_at TEXT NOT NULL
    );
    CREATE INDEX IF NOT EXISTS idx_confirmations_status ON confirmations(status);

    CREATE TABLE IF NOT EXISTS devices (
        id TEXT PRIMARY KEY,
        device_id TEXT NOT NULL UNIQUE,
        display_name TEXT NOT NULL,
        trust_level TEXT NOT NULL,
        owner_user_id TEXT,
        capabilities_json TEXT NOT NULL,
        metadata_json TEXT NOT NULL,
        created_at TEXT NOT NULL,
        last_seen_at TEXT
    );
    CREATE INDEX IF NOT EXISTS idx_devices_owner_user_id ON devices(owner_user_id);

    CREATE TABLE IF NOT EXISTS permissions (
        id TEXT PRIMARY KEY,
        subject_id TEXT NOT NULL,
        capability TEXT NOT NULL,
        status TEXT NOT NULL,
        scope_json TEXT NOT NULL,
        expires_at TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        UNIQUE(subject_id, capability)
    );
    CREATE INDEX IF NOT EXISTS idx_permissions_subject_id ON permissions(subject_id);

    CREATE TABLE IF NOT EXISTS sync_events (
        id TEXT PRIMARY KEY,
        device_id TEXT NOT NULL,
        event_type TEXT NOT NULL,
        payload_json TEXT NOT NULL,
        status TEXT NOT NULL,
        created_at TEXT NOT NULL,
        acknowledged_at TEXT
    );
    CREATE INDEX IF NOT EXISTS idx_sync_events_device_id ON sync_events(device_id);
    CREATE INDEX IF NOT EXISTS idx_sync_events_created_at ON sync_events(created_at);

    CREATE TABLE IF NOT EXISTS tool_executions (
        id TEXT PRIMARY KEY,
        request_id TEXT NOT NULL,
        tool_name TEXT NOT NULL,
        arguments_json TEXT NOT NULL,
        success INTEGER NOT NULL,
        output_json TEXT,
        error TEXT,
        actor_id TEXT,
        created_at TEXT NOT NULL
    );
    CREATE INDEX IF NOT EXISTS idx_tool_executions_created_at ON tool_executions(created_at);
    """,
)


REQUIRED_TABLES = (
    "audit_events",
    "memories",
    "confirmations",
    "devices",
    "permissions",
    "sync_events",
)


def run_migrations(connection: sqlite3.Connection) -> None:
    for migration in MIGRATIONS:
        connection.executescript(migration)
