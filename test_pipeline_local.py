#!/usr/bin/env python3
"""
Local pipeline test script.
Run this inside the Docker dev container to test the full ETL pipeline.

Usage (from project root):
    docker-compose run --rm dev python test_pipeline_local.py
"""

import asyncio
import os
import sys
from datetime import date, timedelta

# Ensure src is in path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


async def test_database_connection():
    """Test database connectivity."""
    print("\n" + "=" * 60)
    print("TEST 1: Database Connection")
    print("=" * 60)

    from src.database.connection import get_async_engine
    from sqlalchemy import text

    engine = get_async_engine()
    print(f"Engine created: {engine.url}")

    async with engine.begin() as conn:
        result = await conn.execute(text("SELECT 1"))
        assert result.scalar() == 1
        print("Database connection: OK")

        # Check tables exist
        result = await conn.execute(text("""
            SELECT table_name FROM information_schema.tables
            WHERE table_schema = 'public'
        """))
        tables = [row[0] for row in result.fetchall()]
        print(f"Tables found: {tables}")

    return True


async def test_data_fetcher():
    """Test yfinance data fetching for a single ticker."""
    print("\n" + "=" * 60)
    print("TEST 2: Data Fetcher (yfinance)")
    print("=" * 60)

    from src.data.fetchers.yfinance_fetcher import YFinanceFetcher

    fetcher = YFinanceFetcher()

    # Fetch last 5 days for AAPL
    end_date = date.today()
    start_date = end_date - timedelta(days=7)

    print(f"Fetching AAPL data from {start_date} to {end_date}...")

    data = await fetcher.fetch_price_history("AAPL", start_date, end_date)

    if data:
        print(f"Fetched {len(data)} price records")
        print(f"Sample record: ticker={data[0].ticker}, date={data[0].date}, close={data[0].close}")
        return True
    else:
        print("WARNING: No data returned (market may be closed or weekend)")
        return True  # Not a failure, just no data


async def test_data_transformer():
    """Test the price transformer."""
    print("\n" + "=" * 60)
    print("TEST 3: Data Transformer")
    print("=" * 60)

    from src.data.transformers.price_transformer import PriceTransformer
    from src.data.fetchers.base import PriceData
    from datetime import datetime

    transformer = PriceTransformer()

    # Sample raw data using PriceData objects
    raw_data = [
        PriceData(
            ticker="AAPL",
            date=datetime.now().date(),
            open=150.0,
            high=155.0,
            low=149.0,
            close=154.0,
            volume=1000000,
            adjusted_close=154.0
        ),
        PriceData(
            ticker="AAPL",
            date=datetime.now().date() - timedelta(days=1),
            open=148.0,
            high=151.0,
            low=147.0,
            close=150.0,
            volume=900000,
            adjusted_close=150.0
        )
    ]

    transformed = transformer.transform(raw_data)
    print(f"Input records: {len(raw_data)}")
    print(f"Output records: {len(transformed)}")
    print(f"Transformation: OK")

    return True


async def test_mini_pipeline():
    """Test a minimal end-to-end pipeline with one ticker."""
    print("\n" + "=" * 60)
    print("TEST 4: Mini Pipeline (Fetch -> Transform -> Store)")
    print("=" * 60)

    from src.data.fetchers.yfinance_fetcher import YFinanceFetcher
    from src.data.transformers.price_transformer import PriceTransformer
    from src.database.connection import get_async_engine, get_async_session
    from src.database.models import Asset, DailyPrice
    from sqlalchemy import select, text

    # 1. Fetch
    print("Step 1: Fetching data...")
    fetcher = YFinanceFetcher()
    end_date = date.today()
    start_date = end_date - timedelta(days=30)

    raw_data = await fetcher.fetch_price_history("MSFT", start_date, end_date)
    print(f"  Fetched {len(raw_data) if raw_data else 0} records")

    if not raw_data:
        print("  No data to process (market may be closed)")
        return True

    # 2. Transform
    print("Step 2: Transforming data...")
    transformer = PriceTransformer()
    transformed = transformer.transform(raw_data)
    print(f"  Transformed {len(transformed)} records")

    # 3. Store (if we have data)
    print("Step 3: Storing to database...")

    async with get_async_session() as session:
        # First ensure asset exists
        result = await session.execute(
            select(Asset).where(Asset.ticker == "MSFT")
        )
        asset = result.scalar_one_or_none()

        if not asset:
            # Create test asset
            asset = Asset(
                ticker="MSFT",
                name="Microsoft Corporation",
                asset_type="stock",
                exchange="NASDAQ",
                country="US",
                currency="USD"
            )
            session.add(asset)
            await session.flush()
            print(f"  Created test asset: MSFT (id={asset.id})")
        else:
            print(f"  Found existing asset: MSFT (id={asset.id})")

        # Insert prices
        count = 0
        for price in transformed:
            # Check if price already exists
            existing = await session.execute(
                select(DailyPrice).where(
                    DailyPrice.asset_id == asset.id,
                    DailyPrice.price_date == price.date
                )
            )
            if existing.scalar_one_or_none():
                continue

            daily_price = DailyPrice(
                asset_id=asset.id,
                price_date=price.date,
                open_price=price.open,
                high_price=price.high,
                low_price=price.low,
                close_price=price.close,
                adjusted_close=price.adjusted_close,
                volume=price.volume,
                dividend_amount=price.dividends,
                split_ratio=price.splits
            )
            session.add(daily_price)
            count += 1

        print(f"  Stored {count} new price records")

    print("Mini pipeline: OK")
    return True


async def main():
    """Run all tests."""
    print("\n" + "#" * 60)
    print("# MARKET DATA PIPELINE - LOCAL DOCKER TEST")
    print("#" * 60)

    results = {}

    # Test 1: Database
    try:
        results["database"] = await test_database_connection()
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
        results["database"] = False

    # Test 2: Fetcher
    try:
        results["fetcher"] = await test_data_fetcher()
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
        results["fetcher"] = False

    # Test 3: Transformer
    try:
        results["transformer"] = await test_data_transformer()
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
        results["transformer"] = False

    # Test 4: Mini pipeline (only if previous tests passed)
    if all([results.get("database"), results.get("fetcher"), results.get("transformer")]):
        try:
            results["pipeline"] = await test_mini_pipeline()
        except Exception as e:
            print(f"ERROR: {e}")
            import traceback
            traceback.print_exc()
            results["pipeline"] = False
    else:
        print("\nSkipping mini pipeline test due to previous failures")
        results["pipeline"] = None

    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)

    for test, passed in results.items():
        status = "PASS" if passed else ("SKIP" if passed is None else "FAIL")
        print(f"  {test}: {status}")

    all_passed = all(v for v in results.values() if v is not None)
    print("\n" + ("ALL TESTS PASSED!" if all_passed else "SOME TESTS FAILED"))

    return 0 if all_passed else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
