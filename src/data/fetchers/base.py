"""Base fetcher class for data retrieval."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any, Dict, List, Optional

import logging

logger = logging.getLogger(__name__)


@dataclass
class FetchedData:
    ticker: str
    data: Dict[str, Any]
    success: bool
    error_message: Optional[str] = None
    fetch_time: datetime = None


@dataclass
class PriceData:
    ticker: str
    date: date
    open: Optional[float]
    high: Optional[float]
    low: Optional[float]
    close: Optional[float]
    adjusted_close: Optional[float]
    volume: Optional[int]
    dividends: float = 0
    splits: float = 1


class BaseFetcher(ABC):
    def __init__(self, rate_limiter=None, max_retries: int = 3):
        self.rate_limiter = rate_limiter
        self.max_retries = max_retries

    @abstractmethod
    async def fetch_price_history(
        self,
        ticker: str,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> List[PriceData]:
        """Fetch price history for a ticker."""
        pass

    @abstractmethod
    def fetch_tickers(self) -> List[str]:
        """Get list of available tickers."""
        pass

    @abstractmethod
    def validate_ticker(self, ticker: str) -> bool:
        """Check if a ticker is valid."""
        pass

    async def fetch_with_retry(
        self,
        fetch_func,
        *args,
        **kwargs,
    ) -> Any:
        """Execute a fetch function with retry logic."""
        import asyncio
        from tenacity import (
            retry,
            stop_after_attempt,
            wait_exponential,
            retry_if_exception_type,
            before_sleep,
        )

        @retry(
            stop=stop_after_attempt(self.max_retries),
            wait=wait_exponential(multiplier=1, min=2, max=60),
            retry=retry_if_exception_type((ConnectionError, TimeoutError)),
            before_sleep=before_sleep(lambda retry_state: logger.warning(
                f"Retrying {fetch_func.__name__} for {args}, "
                f"attempt {retry_state.attempt_number}"
            )),
        )
        async def _fetch():
            if self.rate_limiter:
                await self.rate_limiter.acquire()
            return await fetch_func(*args, **kwargs)

        return await _fetch()
