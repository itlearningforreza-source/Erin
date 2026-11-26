#!/usr/bin/env python3
"""Start ingestion pipeline to populate DuckDB with real data."""

import sys
import asyncio
import logging
from datetime import datetime, date, timedelta

sys.path.insert(0, '/home/rezaahmadkhairuddin/ERIN/apps/api/src')
sys.path.insert(0, '/home/rezaahmadkhairuddin/ERIN/packages/market-intel/src')
sys.path.insert(0, '/home/rezaahmadkhairuddin/ERIN/packages/data-infra/src')

from erin.data_infra.ingestion.pipeline import IngestionPipeline, JobPriority
from erin.data_infra.storage.duckdb import DuckDBStorage
from erin.data_infra.storage.sqlite import SQLiteStorage
from erin.market_intel.adapters.registry import provider_registry, initialize_provider_registry
from erin.api.core.database import get_sqlite_connection, sqlite_transaction

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def main():
    print("Starting ingestion pipeline...")
    
    # Initialize provider registry
    registry = initialize_provider_registry()
    await registry.initialize_all()
    
    # Get yfinance provider
    yfinance = registry.get('yfinance')
    if not yfinance:
        print("yfinance provider not available")
        return
    
    # Initialize storage
    duckdb_storage = DuckDBStorage()
    sqlite_storage = SQLiteStorage()
    
    # Create pipeline
    pipeline = IngestionPipeline(
        provider_registry=registry,
        storage_backend=duckdb_storage,
        max_concurrent_jobs=2
    )
    
    await pipeline.start()
    
    # Get all instruments from SQLite
    with sqlite_transaction() as conn:
        cursor = conn.execute("SELECT composite_ticker, figi FROM instruments WHERE is_active = 1")
        instruments = cursor.fetchall()
    
    symbols = [row['composite_ticker'].replace('.US', '') for row in instruments]
    print(f"Found {len(symbols)} instruments to ingest")
    
    # Submit historical data ingestion job
    end_date = date.today()
    start_date = end_date - timedelta(days=365)  # 1 year of history
    
    job_id = await pipeline.submit_job(
        provider='yfinance',
        dataset='historical',
        params={
            'symbols': symbols,
            'start': start_date.isoformat(),
            'end': end_date.isoformat(),
            'frequency': '1d',
            'adjustment': 'none'
        },
        priority=JobPriority.HIGH
    )
    
    print(f"Submitted historical ingestion job: {job_id}")
    
    # Also submit quotes job for real-time data
    job_id2 = await pipeline.submit_job(
        provider='yfinance',
        dataset='quotes',
        params={'symbols': symbols},
        priority=JobPriority.NORMAL
    )
    
    print(f"Submitted quotes ingestion job: {job_id2}")
    
    # Wait for jobs to complete
    print("Waiting for jobs to complete...")
    max_wait = 300  # 5 minutes
    waited = 0
    while waited < max_wait:
        await asyncio.sleep(10)
        waited += 10
        
        job1 = await pipeline.get_job_status(job_id)
        job2 = await pipeline.get_job_status(job_id2)
        
        if job1 and job2:
            print(f"Job 1: {job1.status.value} (processed: {job1.records_processed}, failed: {job1.records_failed})")
            print(f"Job 2: {job2.status.value} (processed: {job2.records_processed}, failed: {job2.records_failed})")
            
            if job1.status.value in ['COMPLETED', 'FAILED', 'CANCELLED'] and \
               job2.status.value in ['COMPLETED', 'FAILED', 'CANCELLED']:
                break
    
    # Check final results
    job1 = await pipeline.get_job_status(job_id)
    job2 = await pipeline.get_job_status(job_id2)
    
    print(f"\nFinal Results:")
    print(f"Historical: {job1.status.value} - Processed: {job1.records_processed}, Failed: {job1.records_failed}")
    if job1.error_message:
        print(f"  Error: {job1.error_message}")
    print(f"Quotes: {job2.status.value} - Processed: {job2.records_processed}, Failed: {job2.records_failed}")
    if job2.error_message:
        print(f"  Error: {job2.error_message}")
    
    # Verify data in DuckDB
    conn = duckdb_storage._get_connection()
    cursor = conn.execute("SELECT COUNT(*) FROM normalized_quotes")
    print(f"\nNormalized quotes in DuckDB: {cursor.fetchone()[0]}")
    
    cursor = conn.execute("SELECT COUNT(*) FROM adjusted_quotes")
    print(f"Adjusted quotes in DuckDB: {cursor.fetchone()[0]}")
    
    cursor = conn.execute("SELECT COUNT(DISTINCT figi) FROM normalized_quotes")
    print(f"Unique instruments in normalized_quotes: {cursor.fetchone()[0]}")
    
    await pipeline.stop()
    print("\nIngestion pipeline stopped.")

if __name__ == '__main__':
    asyncio.run(main())
