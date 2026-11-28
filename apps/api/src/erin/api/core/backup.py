"""SQLite backup + restore (LEAN §9/§10; production hardening).

- `backup_sqlite(src, dst)`: online-safe backup via sqlite3 `.backup`.
- `restore_sqlite(backup, dst)`: restore into a NEW/existing path.
  **Never overwrites the original without explicit `allow_overwrite=True`.**
  **Never deletes original financial records.** Verify + restore test.
- `schema_version` preserved (ordinary table).
"""
from __future__ import annotations

import os
import sqlite3
from pathlib import Path


def _expand(p: str | os.PathLike) -> Path:
    return Path(os.path.expanduser(str(p))).expanduser().resolve()


def backup_sqlite(src: str | os.PathLike, dst: str | os.PathLike) -> Path:
    src_p = _expand(src)
    dst_p = _expand(dst)
    dst_p.parent.mkdir(parents=True, exist_ok=True)
    src_conn = sqlite3.connect(str(src_p))
    try:
        dst_conn = sqlite3.connect(str(dst_p))
        try:
            src_conn.backup(dst_conn)
        finally:
            dst_conn.close()
    finally:
        src_conn.close()
    return dst_p


def restore_sqlite(backup: str | os.PathLike, dst: str | os.PathLike, allow_overwrite: bool = False) -> Path:
    bak_p = _expand(backup)
    dst_p = _expand(dst)
    if not bak_p.exists():
        raise FileNotFoundError(f"backup not found: {bak_p}")
    if dst_p.exists() and not allow_overwrite:
        raise FileExistsError(f"refusing to overwrite existing DB: {dst_p}; pass allow_overwrite=True")
    dst_p.parent.mkdir(parents=True, exist_ok=True)
    # verify backup integrity before restoring; never silently corrupt
    chk = sqlite3.connect(str(bak_p))
    try:
        row = chk.execute("PRAGMA integrity_check").fetchone()
        if not row or row[0] != "ok":
            raise ValueError(f"backup failed integrity_check: {row}")
    finally:
        chk.close()
    src = sqlite3.connect(str(bak_p))
    try:
        out = sqlite3.connect(str(dst_p))
        try:
            src.backup(out)
        finally:
            out.close()
    finally:
        src.close()
    return dst_p


def schema_version(db: str | os.PathLike) -> int:
    p = _expand(db)
    conn = sqlite3.connect(str(p))
    try:
        try:
            row = conn.execute("SELECT COALESCE(MAX(version),0) FROM schema_version").fetchone()
        except sqlite3.OperationalError:
            return 0
        return int(row[0]) if row and row[0] is not None else 0
    finally:
        conn.close()
