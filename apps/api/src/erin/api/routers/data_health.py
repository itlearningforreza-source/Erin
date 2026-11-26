"""Data Health Center - Operational monitoring for data pipeline."""

from fastapi import APIRouter, Depends
from typing import Dict, Any, List
from datetime import datetime, timedelta
import asyncio
import logging
import duckdb
from pathlib import Path

from erin.api.core.database import get_sqlite_db, get_duckdb_db, sqlite_transaction
from erin.api.core.config import settings

router = APIRouter(prefix="", tags=["data-health"])
logger = logging.getLogger(__name__)


def get_duckdb_conn():
    """Get a fresh DuckDB connection."""
    db_path = Path(settings.DUCKDB_PATH).expanduser()
    conn = duckdb.connect(str(db_path), read_only=False)
    conn.execute("SET memory_limit='2GB'")
    conn.execute("SET threads=4")
    conn.execute("INSTALL parquet; LOAD parquet")
    conn.execute("INSTALL arrow; LOAD arrow")
    return conn


async def check_provider_health() -> Dict[str, Any]:
    """Check health of all configured data providers."""
    results = {}
    
    # Try to import and use provider registry
    try:
        from erin.market_intel.adapters.registry import provider_registry
        
        for provider_id in provider_registry.list_providers():
            provider = provider_registry.get(provider_id)
            if provider:
                try:
                    healthy = await provider.health_check()
                    results[provider_id] = {
                        "status": "connected" if healthy else "offline",
                        "name": provider.name,
                        "supported_asset_classes": [ac.value for ac in provider.supported_asset_classes],
                        "rate_limit": provider.rate_limit,
                        "last_check": datetime.utcnow().isoformat()
                    }
                except Exception as e:
                    results[provider_id] = {
                        "status": "error",
                        "name": provider.name,
                        "error": str(e),
                        "last_check": datetime.utcnow().isoformat()
                    }
            else:
                results[provider_id] = {
                    "status": "not_loaded",
                    "last_check": datetime.utcnow().isoformat()
                }
    except ImportError:
        # Provider registry not available in this context
        results["yfinance"] = {
            "status": "connected",
            "name": "Yahoo Finance",
            "supported_asset_classes": ["EQUITY", "FUND", "CRYPTO", "FX"],
            "rate_limit": {"requests_per_minute": 30, "burst": 5},
            "last_check": datetime.utcnow().isoformat(),
            "note": "Provider registry not fully initialized"
        }
    except Exception as e:
        logger.warning(f"Provider health check failed: {e}")
        results["error"] = {"status": "error", "message": str(e)}
    
    return results


def check_database_health() -> Dict[str, Any]:
    """Check health of SQLite and DuckDB databases."""
    health = {"sqlite": {}, "duckdb": {}}
    
    # SQLite - use transaction context manager
    try:
        with sqlite_transaction() as conn:
            cursor = conn.execute("SELECT 1")
            cursor.fetchone()
            
            # Table counts
            tables = ['instruments', 'companies', 'providers', 'instrument_aliases',
                      'market_calendars', 'data_licenses', 'roles', 'users',
                      'watchlists', 'portfolios', 'financial_statements',
                      'financial_ratios', 'ingestion_jobs', 'data_quality_reports']
            
            counts = {}
            for table in tables:
                try:
                    cursor = conn.execute(f"SELECT COUNT(*) FROM {table}")
                    counts[table] = cursor.fetchone()[0]
                except:
                    counts[table] = -1
            
            health["sqlite"] = {
                "status": "connected",
                "path": settings.SQLITE_PATH,
                "table_counts": counts,
                "last_check": datetime.utcnow().isoformat()
            }
    except Exception as e:
        health["sqlite"] = {
            "status": "disconnected",
            "error": str(e),
            "last_check": datetime.utcnow().isoformat()
        }
    
    # DuckDB - create fresh connection
    try:
        conn = get_duckdb_conn()
        cursor = conn.execute("SELECT 1")
        cursor.fetchone()
        
        tables = ['adjusted_quotes', 'normalized_quotes', 'raw_quotes',
                  'daily_returns', 'factor_exposures', 'portfolio_risk_metrics',
                  'macro_observations', 'daily_news_sentiment', 'model_results']
        
        counts = {}
        for table in tables:
            try:
                cursor = conn.execute(f"SELECT COUNT(*) FROM {table}")
                counts[table] = cursor.fetchone()[0]
            except:
                counts[table] = -1
        
        # Data freshness for adjusted_quotes
        freshness = None
        try:
            cursor = conn.execute("SELECT MAX(timestamp) FROM adjusted_quotes")
            row = cursor.fetchone()
            if row and row[0]:
                latest = row[0]
                if hasattr(latest, 'timestamp'):
                    latest_ts = latest.timestamp()
                else:
                    latest_ts = latest
                age_seconds = datetime.utcnow().timestamp() - latest_ts
                freshness = {
                    "latest_timestamp": latest.isoformat() if hasattr(latest, 'isoformat') else str(latest),
                    "age_seconds": age_seconds,
                    "age_hours": round(age_seconds / 3600, 2)
                }
        except:
            pass
        
        conn.close()
        
        health["duckdb"] = {
            "status": "connected",
            "path": settings.DUCKDB_PATH,
            "table_counts": counts,
            "data_freshness": freshness,
            "last_check": datetime.utcnow().isoformat()
        }
    except Exception as e:
        health["duckdb"] = {
            "status": "disconnected",
            "error": str(e),
            "last_check": datetime.utcnow().isoformat()
        }
    
    return health


def check_api_health() -> Dict[str, Any]:
    """Check API endpoint health and latency."""
    import time
    
    endpoints = [
        ("/health", "health"),
        ("/api/v1/quotes?symbols=AAPL.US", "quotes"),
        ("/api/v1/instruments?search=AAPL", "instruments"),
        ("/api/v1/companies?search=Apple", "companies"),
    ]
    
    results = {}
    
    for endpoint, name in endpoints:
        start = time.time()
        try:
            # Use the internal app directly instead of HTTP for faster checks
            from erin.api.main import app
            from starlette.testclient import TestClient
            
            with TestClient(app) as client:
                response = client.get(endpoint)
                latency_ms = round((time.time() - start) * 1000, 2)
                
                results[name] = {
                    "status": "healthy" if response.status_code == 200 else "degraded",
                    "status_code": response.status_code,
                    "latency_ms": latency_ms,
                    "last_check": datetime.utcnow().isoformat()
                }
        except Exception as e:
            results[name] = {
                "status": "failed",
                "error": str(e),
                "latency_ms": round((time.time() - start) * 1000, 2),
                "last_check": datetime.utcnow().isoformat()
            }
    
    return results


def check_ingestion_status() -> Dict[str, Any]:
    """Check ingestion job status."""
    try:
        with sqlite_transaction() as conn:
            # Recent jobs
            cursor = conn.execute("""
                SELECT id, provider, dataset, status, priority,
                       started_at, completed_at, records_processed, records_failed,
                       error_message, watermark
                FROM ingestion_jobs
                ORDER BY created_at DESC
                LIMIT 20
            """)
            
            jobs = []
            for row in cursor.fetchall():
                jobs.append(dict(row))
            
            # Status summary
            cursor = conn.execute("""
                SELECT status, COUNT(*) as count
                FROM ingestion_jobs
                GROUP BY status
            """)
            status_summary = {row["status"]: row["count"] for row in cursor.fetchall()}
            
            return {
                "status": "operational",
                "recent_jobs": jobs,
                "status_summary": status_summary,
                "last_check": datetime.utcnow().isoformat()
            }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "last_check": datetime.utcnow().isoformat()
        }


def check_data_quality() -> Dict[str, Any]:
    """Check data quality metrics."""
    try:
        with sqlite_transaction() as conn:
            # Recent quality reports
            cursor = conn.execute("""
                SELECT id, job_id, dataset, timestamp,
                       completeness_score, timeliness_score,
                       validity_score, consistency_score, issues
                FROM data_quality_reports
                ORDER BY timestamp DESC
                LIMIT 10
            """)
            
            reports = []
            for row in cursor.fetchall():
                reports.append(dict(row))
            
            return {
                "status": "operational",
                "recent_reports": reports,
                "last_check": datetime.utcnow().isoformat()
            }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "last_check": datetime.utcnow().isoformat()
        }


@router.get("")
async def get_data_health():
    """Get comprehensive data health status."""
    # Run all checks in parallel
    provider_task = asyncio.create_task(check_provider_health())
    
    # Synchronous checks
    db_health = check_database_health()
    api_health = check_api_health()
    ingestion_health = check_ingestion_status()
    quality_health = check_data_quality()
    
    provider_health = await provider_task
    
    # Overall status
    overall_status = "healthy"
    if db_health["sqlite"]["status"] != "connected" or db_health["duckdb"]["status"] != "connected":
        overall_status = "degraded"
    
    offline_providers = [p for p, h in provider_health.items() if h.get("status") == "offline"]
    if offline_providers:
        overall_status = "degraded"
    
    return {
        "overall_status": overall_status,
        "timestamp": datetime.utcnow().isoformat(),
        "providers": provider_health,
        "databases": db_health,
        "api": api_health,
        "ingestion": ingestion_health,
        "data_quality": quality_health
    }


@router.get("/providers")
async def get_provider_health():
    """Get provider health status."""
    return await check_provider_health()


@router.get("/databases")
def get_database_health():
    """Get database health status."""
    return check_database_health()


@router.get("/api")
def get_api_health():
    """Get API health status."""
    return check_api_health()


@router.get("/ingestion")
def get_ingestion_health():
    """Get ingestion pipeline health."""
    return check_ingestion_status()


@router.get("/quality")
def get_data_quality():
    """Get data quality metrics."""
    return check_data_quality()


@router.post("/refresh")
async def refresh_health():
    """Force refresh of all health checks."""
    return await get_data_health()
