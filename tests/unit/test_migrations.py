"""Versioned, ordered, non-destructive migrations (LEAN §4/§5)."""
import sqlite3
import pytest
from erin.api.core.migrations import (
    Migration, apply_migration, apply_migrations, current_version, applied_versions,
    BASELINE_VERSION,
)

def _mem():
    c = sqlite3.connect(":memory:")
    return c

def test_baseline_recorded_and_idempotent():
    c = _mem()
    applied = apply_migrations(c, [Migration(1, "0001_initial_schema")])
    assert applied == [1]
    assert current_version(c) == BASELINE_VERSION
    # re-apply -> no-op
    assert apply_migrations(c, [Migration(1, "0001_initial_schema")]) == []
    assert applied_versions(c) == {1}

def test_ordered_and_no_skip():
    c = _mem()
    calls = []
    def m2(conn): calls.append(2)
    def m3(conn): calls.append(3)
    applied = apply_migrations(c, [Migration(3,"m3",m3), Migration(2,"m2",m2), Migration(1,"m1")])
    assert applied == [1,2,3]      # ascending
    assert calls == [2,3]
    assert current_version(c) == 3

def test_failed_migration_rolls_back_and_not_recorded():
    c = _mem()
    c.execute("CREATE TABLE t(x)")
    def bad(conn):
        conn.execute("INSERT INTO t VALUES (1)")
        raise RuntimeError("boom")
    with pytest.raises(RuntimeError):
        apply_migration(c, Migration(9, "bad", bad))
    # migration not recorded; its inserted row rolled back
    assert 9 not in applied_versions(c)
    assert c.execute("SELECT COUNT(*) FROM t").fetchone()[0] == 0

def test_no_destructive_autoapply():
    c = _mem()
    c.execute("CREATE TABLE keep(x)"); c.execute("INSERT INTO keep VALUES (42)")
    apply_migrations(c, [Migration(1,"0001_initial_schema")])
    assert c.execute("SELECT x FROM keep").fetchone()[0] == 42   # untouched
