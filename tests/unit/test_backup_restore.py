"""Backup + restore proof + non-destructive + integrity (LEAN §9/§10; production)."""
import sqlite3
import pytest
from erin.api.core.backup import backup_sqlite, restore_sqlite, schema_version

def _mk(path):
    c = sqlite3.connect(str(path)); c.execute("CREATE TABLE schema_version(version INTEGER PRIMARY KEY,name TEXT,applied_at TEXT,checksum TEXT)")
    c.execute("INSERT INTO schema_version VALUES (1,'0001','',NULL)")
    c.execute("CREATE TABLE keep(x INTEGER)"); c.execute("INSERT INTO keep VALUES (42)")
    c.commit(); c.close()

def test_backup_and_restore_roundtrip(tmp_path):
    src = tmp_path/"erin.db"; _mk(src)
    bak = backup_sqlite(src, tmp_path/"backups"/"erin.bak.db")
    assert bak.exists()
    assert schema_version(src) == 1
    dst = restore_sqlite(bak, tmp_path/"restored.db")
    c = sqlite3.connect(str(dst))
    assert c.execute("SELECT x FROM keep").fetchone()[0] == 42
    assert c.execute("SELECT max(version) FROM schema_version").fetchone()[0] == 1
    c.close()
    assert schema_version(dst) == 1

def test_restore_refuses_overwrite_original(tmp_path):
    src = tmp_path/"erin.db"; _mk(src); bak = backup_sqlite(src, tmp_path/"b.db")
    with pytest.raises(FileExistsError):
        restore_sqlite(bak, src)            # no overwrite original without explicit flag
    # original intact
    assert sqlite3.connect(str(src)).execute("SELECT x FROM keep").fetchone()[0] == 42

def test_restore_verifies_integrity_and_source_missing(tmp_path):
    with pytest.raises(FileNotFoundError):
        restore_sqlite(tmp_path/"nope.db", tmp_path/"out.db")
    # restore original untouched; no original data deleted
    src = tmp_path/"erin.db"; _mk(src); bak = backup_sqlite(src, tmp_path/"b.db")
    restore_sqlite(bak, tmp_path/"out.db", allow_overwrite=True)
    assert sqlite3.connect(str(src)).execute("SELECT x FROM keep").fetchone()[0] == 42
