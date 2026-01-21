"""Pytest configuration and fixtures."""

import asyncio
import os
import sys
from typing import AsyncGenerator, Generator

import pytest
import pytest_asyncio

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

os.environ["DATABASE_URL"] = "postgresql://test:test@localhost/test"
os.environ["LOG_LEVEL"] = "DEBUG"


@pytest.fixture(scope="session")
def event_loop() -> Generator:
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def sample_ticker() -> str:
    return "AAPL"


@pytest.fixture
def sample_tickers() -> list:
    return ["AAPL", "MSFT", "GOOGL", "AMZN", "META"]


@pytest.fixture
def sample_price_data():
    from src.data.fetchers.base import PriceData
    from datetime import date

    return [
        PriceData(
            ticker="AAPL",
            date=date(2024, 1, 2),
            open=185.50,
            high=187.20,
            low=185.10,
            close=186.80,
            adjusted_close=186.80,
            volume=50000000,
        ),
        PriceData(
            ticker="AAPL",
            date=date(2024, 1, 3),
            open=187.00,
            high=188.50,
            low=186.50,
            close=188.00,
            adjusted_close=188.00,
            volume=48000000,
        ),
    ]


@pytest.fixture
def mock_yfinance_response():
    import pandas as pd
    from datetime import datetime

    data = {
        "Open": [185.50, 187.00],
        "High": [187.20, 188.50],
        "Low": [185.10, 186.50],
        "Close": [186.80, 188.00],
        "Volume": [50000000, 48000000],
        "Dividends": [0.0, 0.0],
        "Stock Splits": [1.0, 1.0],
    }
    index = pd.DatetimeIndex([datetime(2024, 1, 2), datetime(2024, 1, 3)])
    return pd.DataFrame(data, index=index)
