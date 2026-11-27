# RESOURCE_BENCHMARK.md

**Actual measured on this machine** (not estimated). Hardware ~7.5 GB RAM (`free -m` total 7659, available ~3037), 236 GB disk 47% used / 126 GB free. No 8 GB claim; **minimal profile** recommended. 

## Measured
- `from erin.api.main import app`: **wall 3.07 s, max RSS ~91 MB** (`/usr/bin/time -v`; 93228 KB). 
- `pytest tests -q`: **36 passed in ~3–5 s.** 
- `tsc --noEmit` apps/desktop: ~<5 s, 0 errors. `vite build`: ~10 s. `cargo check --workspace`: ~36 s, 1 warning. 
- Disk: `.venv` **6.5 GB**; `apps/desktop/node_modules` ~475 MB; `apps/desktop/dist` ~1.4 MB; Rust `target/` **~21 GB**; repo tracked small. **Local artifacts ~28 GB.** Free 126 GB. 
- RAM during runs ~4.6 GB used system-wide; app import ~91 MB. 

## Storage budget (Part 15)
- `RESOURCE_POLICY` 50 GB initial; **available 126 GB; but artifacts already ~28 GB; not 50 GB guaranteed.** Check actual free. 
- Hot/warm/cold, cache eviction, archive, rehydration, backup rotation, integrity, disk forecasting, emergency acquisition shutdown, never auto-delete critical financial records, atomic writes, compression, dedup, streaming, bounded concurrency, lazy imports/panels, `MAX_MEMORY_MB`,`MAX_CONCURRENT_JOBS`... **declared, not all implemented.** 

## Profiles
- `minimal` default on 8 GB (SQLite+DuckDB, no AI/quant heavy, no K8s/Kafka/Redis); `standard`; `heavy research`; `server`. **Not implemented as switch; app useful with AI/quant disabled? `ENABLE_AI_FEATURES`/`ENABLE_BACKTESTING`... but `ENABLE_PAPER_TRADING=false`; no verified minimal.** 
- **No K8s/Kafka/ClickHouse/Timescale/Postgres required locally.** `docker-compose` Redis only; **no `Dockerfile`.** 
- Heavy unused deps (`torch`,`transformers`,`sentence-transformers`,`quantlib`,`arch`,`cvxpy`,`lancedb`,`redis`,`bullmq`,`numba`,`polars`,`scikit-learn`,`statsmodels`,`semgrep`,`bandit`,K8s/Kafka...). Lazy imports recommended. 

## Not claimed
8 GB safe; 50 GB available; performance; SLAs. 
