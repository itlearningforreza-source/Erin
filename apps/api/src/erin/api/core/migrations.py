"""Versioned, ordered, non-destructive schema migrations.

LEAN STANDARD §4/§5:
- Schema is version-controlled.
- Every schema change is a numbered migration, applied in order.
- `schema_version` records applied migrations.
- Never auto-apply destructive production migrations.
- Never modify a migration after it has been applied (append a new one).

Baseline `0001_initial_schema` wraps the idempotent `CREATE TABLE IF NOT
EXISTS` in `init_db` (already applied implicitly on existing DBs); it is then
recorded so future `0002+` migrations have a stable starting point.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Callable, Optional

MigrationFn = Callable[[sqlite3.Connection], None]

BASELINE_VERSION = 1
BASELINE_NAME = "0001_initial_schema"


@dataclass(frozen=True)
class Migration:
    version: int
    name: str
    fn: Optional[MigrationFn] = None  # None => no-op (schema already created idempotently)
    checksum: Optional[str] = None


def ensure_schema_version_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_version (
            version INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            checksum TEXT
        )
        """
    )


def current_version(conn: sqlite3.Connection) -> int:
    ensure_schema_version_table(conn)
    row = conn.execute("SELECT COALESCE(MAX(version), 0) FROM schema_version").fetchone()
    return int(row[0]) if row and row[0] is not None else 0


def applied_versions(conn: sqlite3.Connection) -> set[int]:
    ensure_schema_version_table(conn)
    return {int(r[0]) for r in conn.execute("SELECT version FROM schema_version").fetchall()}


def apply_migration(conn: sqlite3.Connection, migration: Migration) -> None:
    """Apply one migration inside an atomic SAVEPOINT; record it.

    On error, roll back ONLY this migration; do not leave a partial version.
    Never re-applies an already-applied version. Never destructive automatically.
    """
    ensure_schema_version_table(conn)
    if migration.version in applied_versions(conn):
        return

    # SAVEPOINT nests safely whether or not caller already opened a txn,
    # and is a no-op on autocommit connections. Atomic per migration.
    conn.execute("SAVEPOINT erin_migration")
    try:
        if migration.fn is not None:
            migration.fn(conn)
        conn.execute(
            "INSERT INTO schema_version (version, name, checksum) VALUES (?, ?, ?)",
            (migration.version, migration.name, migration.checksum),
        )
        conn.execute("RELEASE SAVEPOINT erin_migration")
    except Exception:
        conn.execute("ROLLBACK TO SAVEPOINT erin_migration")
        conn.execute("RELEASE SAVEPOINT erin_migration")
        raise


def apply_migrations(conn: sqlite3.Connection, migrations: list[Migration]) -> list[int]:
    """Apply pending migrations in ascending version order. Returns applied versions."""
    ensure_schema_version_table(conn)
    already = applied_versions(conn)
    applied_now: list[int] = []
    for mig in sorted(migrations, key=lambda m: m.version):
        if mig.version in already:
            continue
        apply_migration(conn, mig)
        applied_now.append(mig.version)
        already.add(mig.version)
    return applied_now


def register_baseline(conn: sqlite3.Connection) -> None:
    """Record `0001_initial_schema` once the idempotent baseline DDL has run."""
    apply_migration(conn, Migration(version=BASELINE_VERSION, name=BASELINE_NAME, fn=None))


# Ordered registry. Append new migrations; never edit applied ones.
MIGRATIONS: list[Migration] = [
    Migration(version=BASELINE_VERSION, name=BASELINE_NAME, fn=None),
]
