"""Initial ticker loading script."""

import asyncio
import logging
import sys
from datetime import datetime

sys.path.insert(0, "/var/task/src")

from src.config import settings
from src.database.connection import get_async_session
from src.database.models import Asset, TickerStatus
from src.data.ticker_lists.tickers import get_all_tickers

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def load_tickers():
    tickers_info = get_all_tickers()

    logger.info(f"Loading {len(tickers_info)} tickers into database")

    async with get_async_session() as session:
        loaded = 0
        skipped = 0

        for ticker_info in tickers_info:
            try:
                from sqlalchemy import select

                result = await session.execute(
                    select(Asset).where(Asset.ticker == ticker_info.ticker)
                )
                existing = result.scalar_one_or_none()

                if existing:
                    skipped += 1
                    continue

                asset = Asset(
                    ticker=ticker_info.ticker,
                    name=ticker_info.name,
                    asset_type=ticker_info.asset_type,
                    exchange=ticker_info.exchange,
                    country=ticker_info.country,
                    sector=ticker_info.sector,
                    industry=ticker_info.industry,
                )
                session.add(asset)

                ticker_status = TickerStatus(
                    ticker=ticker_info.ticker,
                    status="pending",
                )
                session.add(ticker_status)

                loaded += 1

                if loaded % 100 == 0:
                    await session.commit()
                    logger.info(f"Loaded {loaded} tickers...")

            except Exception as e:
                logger.error(f"Error loading {ticker_info.ticker}: {e}")
                await session.rollback()

        await session.commit()

    logger.info(f"Ticker loading complete: {loaded} loaded, {skipped} skipped")
    return loaded, skipped


def main():
    start_time = datetime.utcnow()
    loaded, skipped = asyncio.run(load_tickers())
    duration = (datetime.utcnow() - start_time).total_seconds()

    print(f"\nSummary:")
    print(f"  Tickers loaded: {loaded}")
    print(f"  Tickers skipped (already exist): {skipped}")
    print(f"  Total: {loaded + skipped}")
    print(f"  Duration: {duration:.2f} seconds")


if __name__ == "__main__":
    main()
