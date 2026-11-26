#!/usr/bin/env python3
"""Comprehensive database seeding script for ERIN."""

import sys
import os
import json
from datetime import datetime, date, timezone

sys.path.insert(0, '/home/rezaahmadkhairuddin/ERIN/apps/api/src')

from erin.api.core.database import get_sqlite_connection, sqlite_transaction
from erin.api.core.config import settings

UTC = timezone.utc

def utc_now():
    return datetime.now(UTC).isoformat()


def seed_providers():
    """Seed data providers."""
    providers = [
        {
            'id': 'openbb',
            'name': 'OpenBB Platform',
            'base_url': 'http://localhost:6900',
            'auth_type': 'api_key',
            'rate_limit_config': json.dumps({'requests_per_minute': 100, 'burst': 20}),
            'supported_datasets': json.dumps(['quotes', 'historical', 'fundamentals', 'options', 'news']),
            'licensing_terms': 'OpenBB Platform License',
            'is_active': 1,
        },
        {
            'id': 'yfinance',
            'name': 'Yahoo Finance',
            'base_url': 'https://query1.finance.yahoo.com',
            'auth_type': 'none',
            'rate_limit_config': json.dumps({'requests_per_minute': 30, 'burst': 5}),
            'supported_datasets': json.dumps(['quotes', 'historical', 'fundamentals']),
            'licensing_terms': 'Yahoo Finance Terms of Service',
            'is_active': 1,
        },
        {
            'id': 'fred',
            'name': 'FRED (Federal Reserve Economic Data)',
            'base_url': 'https://api.stlouisfed.org',
            'auth_type': 'api_key',
            'rate_limit_config': json.dumps({'requests_per_minute': 120, 'burst': 20}),
            'supported_datasets': json.dumps(['macro', 'economic_indicators']),
            'licensing_terms': 'FRED Terms of Use - Free for non-commercial use',
            'is_active': 1,
        },
        {
            'id': 'alpha_vantage',
            'name': 'Alpha Vantage',
            'base_url': 'https://www.alphavantage.co',
            'auth_type': 'api_key',
            'rate_limit_config': json.dumps({'requests_per_minute': 5, 'burst': 5}),
            'supported_datasets': json.dumps(['quotes', 'historical', 'fundamentals', 'forex', 'crypto']),
            'licensing_terms': 'Alpha Vantage API License',
            'is_active': 1,
        },
        {
            'id': 'sec_edgar',
            'name': 'SEC EDGAR',
            'base_url': 'https://www.sec.gov',
            'auth_type': 'none',
            'rate_limit_config': json.dumps({'requests_per_minute': 10, 'burst': 2}),
            'supported_datasets': json.dumps(['filings', 'financial_statements', 'company_info']),
            'licensing_terms': 'Public Domain - SEC EDGAR',
            'is_active': 1,
        },
    ]
    
    with sqlite_transaction() as conn:
        for p in providers:
            conn.execute("""
                INSERT OR IGNORE INTO providers (id, name, base_url, auth_type, rate_limit_config,
                    supported_datasets, licensing_terms, is_active, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (p['id'], p['name'], p['base_url'], p['auth_type'], p['rate_limit_config'],
                 p['supported_datasets'], p['licensing_terms'], p['is_active'],
                 utc_now(), utc_now())
            )
        print(f"Seeded {len(providers)} providers")


def seed_market_calendars():
    """Seed market calendars for major exchanges."""
    calendars = [
        {
            'exchange': 'NASDAQ',
            'year': 2024,
            'trading_days': json.dumps([]),
            'holidays': json.dumps([
                '2024-01-01', '2024-01-15', '2024-02-19', '2024-03-29',
                '2024-05-27', '2024-06-19', '2024-07-04', '2024-09-02',
                '2024-11-28', '2024-12-25',
            ]),
            'early_closes': json.dumps(['2024-07-03', '2024-11-29', '2024-12-24']),
        },
        {
            'exchange': 'NYSE',
            'year': 2024,
            'trading_days': json.dumps([]),
            'holidays': json.dumps([
                '2024-01-01', '2024-01-15', '2024-02-19', '2024-03-29',
                '2024-05-27', '2024-06-19', '2024-07-04', '2024-09-02',
                '2024-11-28', '2024-12-25',
            ]),
            'early_closes': json.dumps(['2024-07-03', '2024-11-29', '2024-12-24']),
        },
        {
            'exchange': 'LSE',
            'year': 2024,
            'trading_days': json.dumps([]),
            'holidays': json.dumps([
                '2024-01-01', '2024-03-29', '2024-04-01', '2024-05-06',
                '2024-05-27', '2024-08-26', '2024-12-25', '2024-12-26',
            ]),
            'early_closes': json.dumps([]),
        },
        {
            'exchange': 'TSE',
            'year': 2024,
            'trading_days': json.dumps([]),
            'holidays': json.dumps([
                '2024-01-01', '2024-01-08', '2024-02-11', '2024-02-23',
                '2024-03-20', '2024-04-29', '2024-05-03', '2024-05-04',
                '2024-05-05', '2024-05-06', '2024-07-15', '2024-08-11',
                '2024-09-16', '2024-09-23', '2024-10-14', '2024-11-03',
                '2024-11-04', '2024-11-23', '2024-12-31',
            ]),
            'early_closes': json.dumps([]),
        },
    ]
    
    with sqlite_transaction() as conn:
        for cal in calendars:
            conn.execute("""
                INSERT OR IGNORE INTO market_calendars (exchange, year, trading_days, holidays, early_closes)
                VALUES (?, ?, ?, ?, ?)""",
                (cal['exchange'], cal['year'], cal['trading_days'], cal['holidays'], cal['early_closes'])
            )
        print(f"Seeded {len(calendars)} market calendars")


def seed_instruments():
    """Seed common instruments with FIGI mappings and provider aliases."""
    instruments = [
        {
            'figi': 'BBG000B9XRY4',
            'composite_ticker': 'AAPL.US',
            'name': 'Apple Inc.',
            'asset_class': 'EQUITY',
            'primary_exchange': 'NASDAQ',
            'currency': 'USD',
            'country': 'US',
            'sector': 'Technology',
            'industry': 'Consumer Electronics',
            'gics_code': '45201010',
            'aliases': {'openbb': 'AAPL', 'yfinance': 'AAPL', 'alpha_vantage': 'AAPL', 'fred': 'FRED_AAPL'},
        },
        {
            'figi': 'BBG000B9Y5X2',
            'composite_ticker': 'GOOGL.US',
            'name': 'Alphabet Inc. Class A',
            'asset_class': 'EQUITY',
            'primary_exchange': 'NASDAQ',
            'currency': 'USD',
            'country': 'US',
            'sector': 'Communication Services',
            'industry': 'Interactive Media & Services',
            'gics_code': '50201010',
            'aliases': {'openbb': 'GOOGL', 'yfinance': 'GOOGL', 'alpha_vantage': 'GOOGL', 'fred': 'FRED_GOOGL'},
        },
        {
            'figi': 'BBG000C6K6G9',
            'composite_ticker': 'NVDA.US',
            'name': 'NVIDIA Corporation',
            'asset_class': 'EQUITY',
            'primary_exchange': 'NASDAQ',
            'currency': 'USD',
            'country': 'US',
            'sector': 'Technology',
            'industry': 'Semiconductors',
            'gics_code': '45301010',
            'aliases': {'openbb': 'NVDA', 'yfinance': 'NVDA', 'alpha_vantage': 'NVDA', 'fred': 'FRED_NVDA'},
        },
        {
            'figi': 'BBG000BPH459',
            'composite_ticker': 'MSFT.US',
            'name': 'Microsoft Corporation',
            'asset_class': 'EQUITY',
            'primary_exchange': 'NASDAQ',
            'currency': 'USD',
            'country': 'US',
            'sector': 'Technology',
            'industry': 'Software',
            'gics_code': '45101010',
            'aliases': {'openbb': 'MSFT', 'yfinance': 'MSFT', 'alpha_vantage': 'MSFT', 'fred': 'FRED_MSFT'},
        },
        {
            'figi': 'BBG000MM2P62',
            'composite_ticker': 'AMZN.US',
            'name': 'Amazon.com Inc.',
            'asset_class': 'EQUITY',
            'primary_exchange': 'NASDAQ',
            'currency': 'USD',
            'country': 'US',
            'sector': 'Consumer Discretionary',
            'industry': 'Internet & Direct Marketing Retail',
            'gics_code': '25501010',
            'aliases': {'openbb': 'AMZN', 'yfinance': 'AMZN', 'alpha_vantage': 'AMZN', 'fred': 'FRED_AMZN'},
        },
        {
            'figi': 'BBG000N9MNX3',
            'composite_ticker': 'TSLA.US',
            'name': 'Tesla Inc.',
            'asset_class': 'EQUITY',
            'primary_exchange': 'NASDAQ',
            'currency': 'USD',
            'country': 'US',
            'sector': 'Consumer Discretionary',
            'industry': 'Automobiles',
            'gics_code': '25101010',
            'aliases': {'openbb': 'TSLA', 'yfinance': 'TSLA', 'alpha_vantage': 'TSLA', 'fred': 'FRED_TSLA'},
        },
        {
            'figi': 'BBG000BLNNH6',
            'composite_ticker': 'META.US',
            'name': 'Meta Platforms Inc. Class A',
            'asset_class': 'EQUITY',
            'primary_exchange': 'NASDAQ',
            'currency': 'USD',
            'country': 'US',
            'sector': 'Communication Services',
            'industry': 'Interactive Media & Services',
            'gics_code': '50201010',
            'aliases': {'openbb': 'META', 'yfinance': 'META', 'alpha_vantage': 'META', 'fred': 'FRED_META'},
        },
        {
            'figi': 'BBG000BTQZ37',
            'composite_ticker': 'BRK.B.US',
            'name': 'Berkshire Hathaway Inc. Class B',
            'asset_class': 'EQUITY',
            'primary_exchange': 'NYSE',
            'currency': 'USD',
            'country': 'US',
            'sector': 'Financials',
            'industry': 'Multi-Sector Holdings',
            'gics_code': '40201020',
            'aliases': {'openbb': 'BRK.B', 'yfinance': 'BRK-B', 'alpha_vantage': 'BRK.B', 'fred': 'FRED_BRK.B'},
        },
        {
            'figi': 'BBG000PQJVX9',
            'composite_ticker': 'JPM.US',
            'name': 'JPMorgan Chase & Co.',
            'asset_class': 'EQUITY',
            'primary_exchange': 'NYSE',
            'currency': 'USD',
            'country': 'US',
            'sector': 'Financials',
            'industry': 'Diversified Banks',
            'gics_code': '40101010',
            'aliases': {'openbb': 'JPM', 'yfinance': 'JPM', 'alpha_vantage': 'JPM', 'fred': 'FRED_JPM'},
        },
        {
            'figi': 'BBG000V244R6',
            'composite_ticker': 'V.US',
            'name': 'Visa Inc. Class A',
            'asset_class': 'EQUITY',
            'primary_exchange': 'NYSE',
            'currency': 'USD',
            'country': 'US',
            'sector': 'Information Technology',
            'industry': 'Transaction & Payment Processing',
            'gics_code': '45102010',
            'aliases': {'openbb': 'V', 'yfinance': 'V', 'alpha_vantage': 'V', 'fred': 'FRED_V'},
        },
        {
            'figi': 'BBG000BZ3LH3',
            'composite_ticker': 'ASML.NA',
            'name': 'ASML Holding NV',
            'asset_class': 'EQUITY',
            'primary_exchange': 'AMS',
            'currency': 'EUR',
            'country': 'NL',
            'sector': 'Technology',
            'industry': 'Semiconductor Equipment',
            'gics_code': '45301010',
            'aliases': {'openbb': 'ASML', 'yfinance': 'ASML.AS', 'alpha_vantage': 'ASML.AS'},
        },
        {
            'figi': 'BBG000BKK7B3',
            'composite_ticker': 'SAP.DE',
            'name': 'SAP SE',
            'asset_class': 'EQUITY',
            'primary_exchange': 'XETR',
            'currency': 'EUR',
            'country': 'DE',
            'sector': 'Technology',
            'industry': 'Software',
            'gics_code': '45101010',
            'aliases': {'openbb': 'SAP', 'yfinance': 'SAP.DE', 'alpha_vantage': 'SAP.DE'},
        },
        {
            'figi': 'BBG000C4K1H3',
            'composite_ticker': 'NESN.CH',
            'name': 'Nestle SA',
            'asset_class': 'EQUITY',
            'primary_exchange': 'SIX',
            'currency': 'CHF',
            'country': 'CH',
            'sector': 'Consumer Staples',
            'industry': 'Packaged Foods & Meats',
            'gics_code': '30201010',
            'aliases': {'openbb': 'NESN', 'yfinance': 'NESN.SW', 'alpha_vantage': 'NESN.SW'},
        },
        {
            'figi': 'BBG000BDCWV9',
            'composite_ticker': 'HSBC.LN',
            'name': 'HSBC Holdings PLC',
            'asset_class': 'EQUITY',
            'primary_exchange': 'LSE',
            'currency': 'GBP',
            'country': 'GB',
            'sector': 'Financials',
            'industry': 'Diversified Banks',
            'gics_code': '40101010',
            'aliases': {'openbb': 'HSBC', 'yfinance': 'HSBA.L', 'alpha_vantage': 'HSBA.L'},
        },
        {
            'figi': 'BBG000BF5CP7',
            'composite_ticker': '7203.T',
            'name': 'Toyota Motor Corporation',
            'asset_class': 'EQUITY',
            'primary_exchange': 'TSE',
            'currency': 'JPY',
            'country': 'JP',
            'sector': 'Consumer Discretionary',
            'industry': 'Automobiles',
            'gics_code': '25101010',
            'aliases': {'openbb': '7203', 'yfinance': '7203.T', 'alpha_vantage': '7203.T'},
        },
        {
            'figi': 'BBG000BD7VJ0',
            'composite_ticker': 'SPY.US',
            'name': 'SPDR S&P 500 ETF Trust',
            'asset_class': 'FUND',
            'primary_exchange': 'NYSE',
            'currency': 'USD',
            'country': 'US',
            'sector': 'Financials',
            'industry': 'ETF',
            'gics_code': '40201030',
            'aliases': {'openbb': 'SPY', 'yfinance': 'SPY', 'alpha_vantage': 'SPY'},
        },
        {
            'figi': 'BBG000BKYTJ4',
            'composite_ticker': 'QQQ.US',
            'name': 'Invesco QQQ Trust Series 1',
            'asset_class': 'FUND',
            'primary_exchange': 'NASDAQ',
            'currency': 'USD',
            'country': 'US',
            'sector': 'Financials',
            'industry': 'ETF',
            'gics_code': '40201030',
            'aliases': {'openbb': 'QQQ', 'yfinance': 'QQQ', 'alpha_vantage': 'QQQ'},
        },
        {
            'figi': 'BBG000BKYTJ5',
            'composite_ticker': 'VTI.US',
            'name': 'Vanguard Total Stock Market ETF',
            'asset_class': 'FUND',
            'primary_exchange': 'NYSE',
            'currency': 'USD',
            'country': 'US',
            'sector': 'Financials',
            'industry': 'ETF',
            'gics_code': '40201030',
            'aliases': {'openbb': 'VTI', 'yfinance': 'VTI', 'alpha_vantage': 'VTI'},
        },
    ]
    
    with sqlite_transaction() as conn:
        for inst in instruments:
            conn.execute("""
                INSERT OR IGNORE INTO instruments (figi, composite_ticker, name, asset_class,
                    primary_exchange, currency, country, sector, industry, gics_code,
                    is_active, metadata, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (inst['figi'], inst['composite_ticker'], inst['name'], inst['asset_class'],
                 inst['primary_exchange'], inst['currency'], inst['country'],
                 inst['sector'], inst['industry'], inst['gics_code'],
                 1, json.dumps({}), utc_now(), utc_now())
            )
            
            for provider, symbol in inst['aliases'].items():
                conn.execute("""
                    INSERT OR IGNORE INTO instrument_aliases (figi, provider, provider_symbol, is_primary, valid_from)
                    VALUES (?, ?, ?, ?, ?)""",
                    (inst['figi'], provider, symbol, 1, utc_now())
                )
        print(f"Seeded {len(instruments)} instruments with provider aliases")


def seed_companies():
    """Seed major public companies."""
    companies = [
        {
            'id': 'company_aapl',
            'cik': '0000320193',
            'name': 'Apple Inc.',
            'tickers': json.dumps(['AAPL']),
            'primary_exchange': 'NASDAQ',
            'currency': 'USD',
            'sector': 'Technology',
            'industry': 'Consumer Electronics',
            'gics_code': '45201010',
            'headquarters': json.dumps({'city': 'Cupertino', 'state': 'CA', 'country': 'US'}),
            'description': 'Apple Inc. designs, manufactures, and markets smartphones, personal computers, tablets, wearables, and accessories worldwide.',
            'is_active': 1,
        },
        {
            'id': 'company_msft',
            'cik': '0000789019',
            'name': 'Microsoft Corporation',
            'tickers': json.dumps(['MSFT']),
            'primary_exchange': 'NASDAQ',
            'currency': 'USD',
            'sector': 'Technology',
            'industry': 'Software',
            'gics_code': '45101010',
            'headquarters': json.dumps({'city': 'Redmond', 'state': 'WA', 'country': 'US'}),
            'description': 'Microsoft Corporation develops, licenses, and supports software, services, devices, and solutions worldwide.',
            'is_active': 1,
        },
        {
            'id': 'company_nvda',
            'cik': '0001045810',
            'name': 'NVIDIA Corporation',
            'tickers': json.dumps(['NVDA']),
            'primary_exchange': 'NASDAQ',
            'currency': 'USD',
            'sector': 'Technology',
            'industry': 'Semiconductors',
            'gics_code': '45301010',
            'headquarters': json.dumps({'city': 'Santa Clara', 'state': 'CA', 'country': 'US'}),
            'description': 'NVIDIA Corporation provides graphics, and compute and networking solutions in the United States, Taiwan, China, and internationally.',
            'is_active': 1,
        },
        {
            'id': 'company_googl',
            'cik': '0001652044',
            'name': 'Alphabet Inc.',
            'tickers': json.dumps(['GOOGL', 'GOOG']),
            'primary_exchange': 'NASDAQ',
            'currency': 'USD',
            'sector': 'Communication Services',
            'industry': 'Interactive Media & Services',
            'gics_code': '50201010',
            'headquarters': json.dumps({'city': 'Mountain View', 'state': 'CA', 'country': 'US'}),
            'description': 'Alphabet Inc. provides online advertising services in the United States, Europe, the Middle East, Africa, the Asia-Pacific, Canada, and Latin America.',
            'is_active': 1,
        },
        {
            'id': 'company_amzn',
            'cik': '0001018724',
            'name': 'Amazon.com Inc.',
            'tickers': json.dumps(['AMZN']),
            'primary_exchange': 'NASDAQ',
            'currency': 'USD',
            'sector': 'Consumer Discretionary',
            'industry': 'Internet & Direct Marketing Retail',
            'gics_code': '25501010',
            'headquarters': json.dumps({'city': 'Seattle', 'state': 'WA', 'country': 'US'}),
            'description': 'Amazon.com Inc. engages in the retail sale of consumer products and subscriptions through online and physical stores in North America and internationally.',
            'is_active': 1,
        },
        {
            'id': 'company_tsla',
            'cik': '0001318605',
            'name': 'Tesla Inc.',
            'tickers': json.dumps(['TSLA']),
            'primary_exchange': 'NASDAQ',
            'currency': 'USD',
            'sector': 'Consumer Discretionary',
            'industry': 'Automobiles',
            'gics_code': '25101010',
            'headquarters': json.dumps({'city': 'Austin', 'state': 'TX', 'country': 'US'}),
            'description': 'Tesla Inc. designs, develops, manufactures, leases, and sells electric vehicles, and energy generation and storage systems.',
            'is_active': 1,
        },
        {
            'id': 'company_jpm',
            'cik': '0000019617',
            'name': 'JPMorgan Chase & Co.',
            'tickers': json.dumps(['JPM']),
            'primary_exchange': 'NYSE',
            'currency': 'USD',
            'sector': 'Financials',
            'industry': 'Diversified Banks',
            'gics_code': '40101010',
            'headquarters': json.dumps({'city': 'New York', 'state': 'NY', 'country': 'US'}),
            'description': 'JPMorgan Chase & Co. is a financial services firm that operates through four segments: Consumer & Community Banking, Corporate & Investment Bank, Commercial Banking, and Asset & Wealth Management.',
            'is_active': 1,
        },
    ]
    
    with sqlite_transaction() as conn:
        for c in companies:
            conn.execute("""
                INSERT OR IGNORE INTO companies (id, cik, name, tickers, primary_exchange, currency,
                    sector, industry, gics_code, headquarters, description, is_active, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (c['id'], c['cik'], c['name'], c['tickers'], c['primary_exchange'], c['currency'],
                 c['sector'], c['industry'], c['gics_code'], c['headquarters'], c['description'],
                 c['is_active'], utc_now(), utc_now())
            )
        print(f"Seeded {len(companies)} companies")


def seed_users():
    """Seed a system user for data license reviews."""
    with sqlite_transaction() as conn:
        conn.execute("""
            INSERT OR IGNORE INTO users (id, username, email, password_hash, roles, mfa_enabled, 
                last_login, failed_login_attempts, locked_until, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            ('user_system', 'system', 'system@erin.local', 
             '$argon2id$v=19$m=65536,t=3,p=4$placeholder',
             json.dumps(['ADMIN']), 0, None, 0, None,
             utc_now(), utc_now())
            )
        print("Seeded system user")


def seed_data_licenses():
    """Seed data license records."""
    licenses = [
        {
            'provider': 'openbb',
            'dataset': 'all',
            'commercial_use': 1,
            'redistribution': 0,
            'caching_allowed': 1,
            'caching_max_age_days': 1,
            'attribution_required': 1,
            'attribution_text': 'Data provided by OpenBB Platform',
            'retention_max_days': 30,
            'license_url': 'https://openbb.co/license',
            'last_reviewed': date.today().isoformat(),
            'reviewed_by': 'user_system',
            'status': 'ACTIVE',
        },
        {
            'provider': 'yfinance',
            'dataset': 'all',
            'commercial_use': 0,
            'redistribution': 0,
            'caching_allowed': 1,
            'caching_max_age_days': 1,
            'attribution_required': 1,
            'attribution_text': 'Data provided by Yahoo Finance',
            'retention_max_days': 7,
            'license_url': 'https://finance.yahoo.com/terms',
            'last_reviewed': date.today().isoformat(),
            'reviewed_by': 'user_system',
            'status': 'ACTIVE',
        },
        {
            'provider': 'fred',
            'dataset': 'all',
            'commercial_use': 0,
            'redistribution': 0,
            'caching_allowed': 1,
            'caching_max_age_days': 1,
            'attribution_required': 1,
            'attribution_text': 'Data provided by FRED, Federal Reserve Bank of St. Louis',
            'retention_max_days': 30,
            'license_url': 'https://fred.stlouisfed.org/legal/',
            'last_reviewed': date.today().isoformat(),
            'reviewed_by': 'user_system',
            'status': 'ACTIVE',
        },
        {
            'provider': 'alpha_vantage',
            'dataset': 'all',
            'commercial_use': 0,
            'redistribution': 0,
            'caching_allowed': 1,
            'caching_max_age_days': 1,
            'attribution_required': 1,
            'attribution_text': 'Data provided by Alpha Vantage',
            'retention_max_days': 7,
            'license_url': 'https://www.alphavantage.co/terms/',
            'last_reviewed': date.today().isoformat(),
            'reviewed_by': 'user_system',
            'status': 'ACTIVE',
        },
        {
            'provider': 'sec_edgar',
            'dataset': 'all',
            'commercial_use': 1,
            'redistribution': 1,
            'caching_allowed': 1,
            'caching_max_age_days': 30,
            'attribution_required': 1,
            'attribution_text': 'Data provided by SEC EDGAR',
            'retention_max_days': 365,
            'license_url': 'https://www.sec.gov/privacy.htm',
            'last_reviewed': date.today().isoformat(),
            'reviewed_by': 'user_system',
            'status': 'ACTIVE',
        },
    ]
    
    with sqlite_transaction() as conn:
        for lic in licenses:
            conn.execute("""
                INSERT OR IGNORE INTO data_licenses (provider, dataset, commercial_use, redistribution,
                    caching_allowed, caching_max_age_days, attribution_required, attribution_text,
                    retention_max_days, license_url, last_reviewed, reviewed_by, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (lic['provider'], lic['dataset'], lic['commercial_use'], lic['redistribution'],
                 lic['caching_allowed'], lic['caching_max_age_days'], lic['attribution_required'],
                 lic['attribution_text'], lic['retention_max_days'], lic['license_url'],
                 lic['last_reviewed'], lic['reviewed_by'], lic['status'])
            )
        print(f"Seeded {len(licenses)} data licenses")


def main():
    print("Starting ERIN database seeding...")
    print(f"SQLite path: {settings.SQLITE_PATH}")
    print(f"DuckDB path: {settings.DUCKDB_PATH}")
    
    seed_providers()
    seed_market_calendars()
    seed_instruments()
    seed_companies()
    seed_users()
    seed_data_licenses()
    
    # Verify
    conn = get_sqlite_connection()
    tables = ['providers', 'market_calendars', 'instruments', 'instrument_aliases',
              'companies', 'data_licenses', 'roles', 'users']
    for table in tables:
        cursor = conn.execute(f'SELECT COUNT(*) FROM {table}')
        count = cursor.fetchone()[0]
        print(f"  {table}: {count} records")
    conn.close()
    
    print("\nDatabase seeding complete!")

if __name__ == '__main__':
    main()
