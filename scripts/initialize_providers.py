#!/usr/bin/env python3
"""Initialize provider registry and test all providers."""

import sys
import asyncio
import logging

sys.path.insert(0, '/home/rezaahmadkhairuddin/ERIN/apps/api/src')
sys.path.insert(0, '/home/rezaahmadkhairuddin/ERIN/packages/market-intel/src')

from erin.market_intel.adapters.registry import provider_registry, initialize_provider_registry
from erin.api.core.database import get_sqlite_connection, sqlite_transaction

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def initialize_providers():
    print("Initializing provider registry...")
    
    # Initialize with default configs
    registry = initialize_provider_registry()
    
    # Load all configured providers
    await registry.initialize_all()
    
    print(f"Loaded providers: {registry.list_providers()}")
    print(f"Default provider: {registry.get_default()}")
    
    # Test each provider
    for provider_id in registry.list_providers():
        provider = registry.get(provider_id)
        if provider:
            print(f"\nTesting {provider_id} ({provider.name})...")
            try:
                healthy = await provider.health_check()
                print(f"  Health check: {'PASS' if healthy else 'FAIL'}")
                
                if healthy:
                    # Test search
                    results = await provider.search_instruments("AAPL", limit=3)
                    print(f"  Search 'AAPL': {len(results)} results")
                    
                    # Test quotes
                    quotes = await provider.get_quotes(["AAPL"])
                    print(f"  Quotes for AAPL: {len(quotes)} quotes")
                    if quotes:
                        q = quotes.get("AAPL")
                        if q:
                            print(f"    Last: {q.last}, Bid: {q.bid}, Ask: {q.ask}")
            except Exception as e:
                print(f"  Error: {e}")
        else:
            print(f"  Provider {provider_id} not loaded")
    
    return registry

async def main():
    registry = await initialize_providers()
    print("\nProvider initialization complete!")

if __name__ == '__main__':
    asyncio.run(main())
