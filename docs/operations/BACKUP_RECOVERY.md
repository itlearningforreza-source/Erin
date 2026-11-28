# Backup & Recovery (actual)

**No automated backup; no restore proof; no migration rollback.** Root `docs/runbooks` + `market_intel.deployment.backup` + `RESOURCE_POLICY` partial.

## What exists

- `market_intel.deployment.backup` (module; not app-wired; not tested here). 
- SQLite WAL; DuckDB file; `raw_quotes`; `~/.erin/data/*`. 
- **Session backup taken this audit:** `/home/rezaahmadkhairuddin/.erin-backup-20261127-153610`. 

## Manual backup (SQLite/DuckDB safe-ish)

```bash
# stop app; then
sqlite3 ~/.erin/data/erin.db ".backup ~/.erin/backups/erin-$(date +%F).db"
cp ~/.erin/data/erin_analytics.duckdb ~/.erin/backups/erin_analytics-$(date +%F).duckdb
```

## NOT implemented

No backup rotation/retention; no verification; **no restore test; no `pg_dump`; no migration rollback; no `schema_version`.** **No automatic deletion of originals.** 

## Required (Phase 10)

Backup rotation + verify; **demonstrated restore**; migration recoverability; `schema_version`; `VACUUM`/`ANALYZE` scheduling; WAL checkpoint; **never auto-delete original financial records w/o verified backup + explicit retention.**

## Recovery procedure (honest)

1. Stop app. 2. Restore `erin.db`+`erin_analytics.duckdb` from backup. 3. `init_db()` (`CREATE IF NOT EXISTS`; **no down-migration**). 4. Re-run tests. **Restore not proven.**
