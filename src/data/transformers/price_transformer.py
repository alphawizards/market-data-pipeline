"""Data transformers for price data validation and cleaning."""

import logging
from datetime import date
from typing import List, Optional

import pandas as pd

from src.data.fetchers.base import PriceData

logger = logging.getLogger(__name__)


class PriceTransformer:
    def __init__(self, price_tolerance: float = 0.01):
        self.price_tolerance = price_tolerance

    def transform(self, prices: List[PriceData]) -> List[PriceData]:
        transformed = []
        for price in prices:
            try:
                cleaned = self._clean_price(price)
                if self._validate_price(cleaned):
                    transformed.append(cleaned)
                else:
                    logger.warning(f"Invalid price data for {price.ticker} on {price.date}")
            except Exception as e:
                logger.error(f"Error transforming price for {price.ticker}: {e}")
        return transformed

    def _clean_price(self, price: PriceData) -> PriceData:
        return PriceData(
            ticker=price.ticker,
            date=price.date,
            open=self._clean_value(price.open),
            high=self._clean_value(price.high),
            low=self._clean_value(price.low),
            close=self._clean_value(price.close),
            adjusted_close=self._clean_value(price.adjusted_close),
            volume=self._clean_volume(price.volume),
            dividends=price.dividends or 0,
            splits=price.splits or 1,
        )

    def _clean_value(self, value: Optional[float]) -> Optional[float]:
        if value is None:
            return None
        if pd.isna(value):
            return None
        if value < 0:
            return None
        return float(value)

    def _clean_volume(self, volume: Optional[int]) -> Optional[int]:
        if volume is None:
            return None
        if pd.isna(volume):
            return None
        if volume < 0:
            return None
        return int(volume)

    def _validate_price(self, price: PriceData) -> bool:
        if not price.close:
            return False

        if price.high is not None and price.low is not None:
            if price.high < price.low:
                return False

        if price.open is not None and price.close is not None:
            price_change = abs(price.close - price.open) / price.open
            if price_change > 1:
                return False

        if price.volume is not None and price.volume < 0:
            return False

        return True

    def transform_to_dataframe(self, prices: List[PriceData]) -> pd.DataFrame:
        data = []
        for price in prices:
            data.append({
                "ticker": price.ticker,
                "date": price.date,
                "open": price.open,
                "high": price.high,
                "low": price.low,
                "close": price.close,
                "adjusted_close": price.adjusted_close,
                "volume": price.volume,
                "dividends": price.dividends,
                "splits": price.splits,
            })
        return pd.DataFrame(data)

    def remove_duplicates(self, prices: List[PriceData]) -> List[PriceData]:
        seen = set()
        unique = []
        for price in prices:
            key = (price.ticker, price.date)
            if key not in seen:
                seen.add(key)
                unique.append(price)
        return unique

    def sort_by_date(self, prices: List[PriceData]) -> List[PriceData]:
        return sorted(prices, key=lambda p: p.date)

    def filter_by_date_range(
        self,
        prices: List[PriceData],
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> List[PriceData]:
        filtered = prices
        if start_date:
            filtered = [p for p in filtered if p.date >= start_date]
        if end_date:
            filtered = [p for p in filtered if p.date <= end_date]
        return filtered
