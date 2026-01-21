"""Tests for ticker lists."""

import pytest
from src.data.ticker_lists.tickers import (
    get_all_tickers,
    get_tickers_by_type,
    get_tickers_by_country,
    get_tickers_by_exchange,
    get_ticker_symbols,
    TickerInfo,
)


class TestTickerLists:
    def test_get_all_tickers(self):
        tickers = get_all_tickers()
        assert len(tickers) > 0
        assert isinstance(tickers[0], TickerInfo)

    def test_get_tickers_by_type_stock(self):
        stocks = get_tickers_by_type("stock")
        assert len(stocks) > 0
        for ticker in stocks:
            assert ticker.asset_type == "stock"

    def test_get_tickers_by_type_etf(self):
        etfs = get_tickers_by_type("etf")
        assert len(etfs) > 0
        for ticker in etfs:
            assert ticker.asset_type == "etf"

    def test_get_tickers_by_type_commodity(self):
        commodities = get_tickers_by_type("commodity")
        assert len(commodities) > 0
        for ticker in commodities:
            assert ticker.asset_type == "commodity"

    def test_get_tickers_by_country_us(self):
        us_tickers = get_tickers_by_country("US")
        assert len(us_tickers) > 0
        for ticker in us_tickers:
            assert ticker.country == "US"

    def test_get_tickers_by_country_au(self):
        au_tickers = get_tickers_by_country("AU")
        assert len(au_tickers) > 0
        for ticker in au_tickers:
            assert ticker.country == "AU"

    def test_get_tickers_by_exchange_nyse(self):
        nyse_tickers = get_tickers_by_exchange("NYSE")
        assert len(nyse_tickers) > 0
        for ticker in nyse_tickers:
            assert ticker.exchange == "NYSE"

    def test_get_tickers_by_exchange_nasdaq(self):
        nasdaq_tickers = get_tickers_by_exchange("NASDAQ")
        assert len(nasdaq_tickers) > 0
        for ticker in nasdaq_tickers:
            assert ticker.exchange == "NASDAQ"

    def test_get_ticker_symbols(self):
        symbols = get_ticker_symbols()
        assert len(symbols) > 0
        assert "AAPL" in symbols

    def test_no_duplicate_tickers(self):
        symbols = get_ticker_symbols()
        assert len(symbols) == len(set(symbols))

    def test_ticker_info_fields(self):
        ticker = get_all_tickers()[0]
        assert ticker.ticker is not None
        assert ticker.name is not None
        assert ticker.asset_type in ["stock", "etf", "commodity"]
        assert ticker.exchange is not None
        assert ticker.country in ["US", "AU"]
