# Resource Policy (actual vs target)

**Target hardware (master §14):** 8 GB RAM, 256 GB SSD, Intel iGPU, Linux/Fedora. **No measurements here; not proven on target.** Root `RESOURCE_POLICY.md` + `RESOURCE_BENCHMARK.md` partial. **No 50GB quota enforcement.**

## Configured (read, partly enforced)

- DuckDB `memory_limit=2GB`, `threads=4`, `preserve_insertion_order=false`. SQLite `cache_size=-32768`(32MB), WAL, `synchronous=NORMAL`, `temp_store=MEMORY`, `timeout=30`. 
- `MAX_MEMORY_MB=6000`,`MAX_CPU_PERCENT=80`,`MAX_CONCURRENT_JOBS=2`,`RATE_LIMIT_*` read; **not enforced.** 
- `APP_WORKERS=2`. 

## Not implemented

No storage quota, compression policy, dedup, cache expiration, retention, archive, backup rotation, temp cleanup, disk monitoring, lightweight profile, lazy loading proof, bounded caches, streaming ingestion proof, chunked docs proof, background concurrency bound, resource-aware scheduling. **No 50GB cap.** No lazy `yfinance`. `hist` into memory. `diskcache`/`cachetools` dep unused in API. 

## Recommendation (Phase 10 / §14)

Enforce `MAX_MEMORY_MB`, `ERIN_STORAGE_BUDGET_GB=50` w/ safety margin, bounded caches, streaming, DuckDB mem per profile, job bound, retention, backup rotation, monitoring, **measure CPU/RAM/disk/startup/latency/ingestion on 8GB target.**
