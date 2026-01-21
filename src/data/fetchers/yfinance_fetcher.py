"""yfinance data fetcher with rate limiting and error handling."""

import asyncio
import logging
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional

import yfinance as yf
from yfinance import Ticker

from src.data.fetchers.base import BaseFetcher, PriceData
from src.utils.rate_limiter import RateLimiter

logger = logging.getLogger(__name__)


class YFinanceFetcher(BaseFetcher):
    def __init__(
        self,
        requests_per_minute: int = 60,
        timeout: int = 30,
        max_retries: int = 3,
    ):
        super().__init__(max_retries=max_retries)
        self.timeout = timeout
        self.rate_limiter = RateLimiter(requests_per_minute)
        self._ticker_cache: Dict[str, Ticker] = {}

    def fetch_tickers(self) -> List[str]:
        """Get list of supported tickers (placeholder - use ticker lists module)."""
        return []

    def validate_ticker(self, ticker: str) -> bool:
        """Check if a ticker is valid on Yahoo Finance."""
        try:
            ticker_obj = yf.Ticker(ticker)
            info = ticker_obj.info
            return "symbol" in info or "shortName" in info
        except Exception as e:
            logger.debug(f"Ticker validation failed for {ticker}: {e}")
            return False

    async def fetch_price_history(
        self,
        ticker: str,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> List[PriceData]:
        """Fetch price history for a ticker using yfinance."""
        import pandas as pd

        loop = asyncio.get_event_loop()

        try:
            if start_date is None:
                start_date = date(1970, 1, 1)
            if end_date is None:
                end_date = date.today()

            ticker_obj = yf.Ticker(ticker)

            df = await loop.run_in_executor(
                None,
                lambda: ticker_obj.history(
                    start=start_date.isoformat(),
                    end=end_date.isoformat(),
                    interval="1d",
                    auto_adjust=True,
                    actions=True,
                    timeout=self.timeout,
                ),
            )

            if df.empty:
                logger.warning(f"No data returned for {ticker}")
                return []

            prices = []
            for idx, row in df.iterrows():
                price = PriceData(
                    ticker=ticker,
                    date=idx.date() if isinstance(idx, datetime) else idx.date(),
                    open=float(row["Open"]) if pd.notna(row["Open"]) else None,
                    high=float(row["High"]) if pd.notna(row["High"]) else None,
                    low=float(row["Low"]) if pd.notna(row["Low"]) else None,
                    close=float(row["Close"]) if pd.notna(row["Close"]) else None,
                    adjusted_close=float(row["Close"]) if pd.notna(row["Close"]) else None,
                    volume=int(row["Volume"]) if pd.notna(row["Volume"]) else None,
                    dividends=float(row["Dividends"]) if pd.notna(row["Dividends"]) else 0,
                    splits=float(row["Stock Splits"]) if pd.notna(row["Stock Splits"]) else 1,
                )
                prices.append(price)

            logger.info(f"Fetched {len(prices)} price records for {ticker}")
            return prices

        except Exception as e:
            logger.error(f"Error fetching data for {ticker}: {e}")
            return []

    async def fetch_multiple(
        self,
        tickers: List[str],
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        max_concurrent: int = 10,
    ) -> Dict[str, List[PriceData]]:
        """Fetch price history for multiple tickers concurrently."""
        semaphore = asyncio.Semaphore(max_concurrent)

        async def fetch_with_semaphore(ticker: str) -> tuple:
            async with semaphore:
                prices = await self.fetch_price_history(ticker, start_date, end_date)
                return ticker, prices

        tasks = [fetch_with_semaphore(ticker) for ticker in tickers]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        data = {}
        for result in results:
            if isinstance(result, Exception):
                logger.error(f"Unexpected error: {result}")
            else:
                ticker, prices = result
                data[ticker] = prices

        return data

    async def get_ticker_info(self, ticker: str) -> Dict:
        """Get ticker metadata/info."""
        try:
            ticker_obj = yf.Ticker(ticker)
            info = ticker_obj.info
            return {
                "symbol": ticker,
                "name": info.get("shortName", info.get("longName")),
                "exchange": info.get("exchange"),
                "currency": info.get("currency", "USD"),
                "sector": info.get("sector"),
                "industry": info.get("industry"),
                "market_cap": info.get("marketCap"),
            }
        except Exception as e:
            logger.error(f"Error fetching info for {ticker}: {e}")
            return {}

    async def download_and_save_batch(
        self,
        tickers: List[str],
        start_date: date,
        end_date: date,
        progress: bool = True,
    ) -> Dict[str, List[PriceData]]:
        """Download batch data using yfinance's built-in multi-threading."""
        import pandas as pd

        try:
            data = yf.download(
                tickers,
                start=start_date.isoformat(),
                end=end_date.isoformat(),
                interval="1d",
                auto_adjust=True,
                actions=True,
                threads=True,
                progress=progress,
                timeout=self.timeout,
            )

            result = {}
            for ticker in tickers:
                try:
                    ticker_data = data.xs(ticker, level=1, axis=1) if ticker in data.columns.get_level_values(1) else pd.DataFrame()
                    
                    if ticker_data.empty:
                        logger.warning(f"No data for {ticker}")
                        result[ticker] = []
                        continue

                    prices = []
                    for idx, row in ticker_data.iterrows():
                        price = PriceData(
                            ticker=ticker,
                            date=idx.date(),
                            open=float(row["Open"]) if pd.notna(row["Open"]) else None,
                            high=float(row["High"]) if pd.notna(row["High"]) else None,
                            low=float(row["Low"]) if pd.notna(row["Low"]) else None,
                            close=float(row["Close"]) if pd.notna(row["Close"]) else None,
                            adjusted_close=float(row["Close"]) if pd.notna(row["Close"]) else None,
                            volume=int(row["Volume"]) if pd.notna(row["Volume"]) else None,
                        )
                        prices.append(price)
                    
                    result[ticker] = prices
                except Exception as e:
                    logger.error(f"Error processing {ticker}: {e}")
                    result[ticker] = []

            return result

        except Exception as e:
            logger.error(f"Batch download failed: {e}")
            return {ticker: [] for ticker in tickers}
