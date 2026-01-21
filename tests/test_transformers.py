"""Tests for price transformer."""

import pytest
from datetime import date
from src.data.transformers.price_transformer import PriceTransformer
from src.data.fetchers.base import PriceData


class TestPriceTransformer:
    @pytest.fixture
    def transformer(self):
        return PriceTransformer()

    def test_transform_valid_prices(self, transformer, sample_price_data):
        result = transformer.transform(sample_price_data)
        assert len(result) == 2
        assert result[0].ticker == "AAPL"
        assert result[0].open == 185.50

    def test_transform_removes_invalid_prices(self, transformer):
        invalid_prices = [
            PriceData(
                ticker="TEST",
                date=date(2024, 1, 1),
                open=None,
                high=None,
                low=None,
                close=None,
                adjusted_close=None,
                volume=None,
            )
        ]
        result = transformer.transform(invalid_prices)
        assert len(result) == 0

    def test_transform_removes_duplicates(self, transformer, sample_price_data):
        duplicate = sample_price_data + [
            PriceData(
                ticker="AAPL",
                date=date(2024, 1, 2),
                open=185.50,
                high=187.20,
                low=185.10,
                close=186.80,
                adjusted_close=186.80,
                volume=50000000,
            )
        ]
        result = transformer.transform(duplicate)
        unique = transformer.remove_duplicates(result)
        assert len(unique) == 2

    def test_transform_sorts_by_date(self, transformer):
        prices = [
            PriceData(
                ticker="AAPL",
                date=date(2024, 1, 5),
                open=190.0,
                high=191.0,
                low=189.0,
                close=190.5,
                adjusted_close=190.5,
                volume=100000,
            ),
            PriceData(
                ticker="AAPL",
                date=date(2024, 1, 2),
                open=185.0,
                high=186.0,
                low=184.0,
                close=185.5,
                adjusted_close=185.5,
                volume=50000,
            ),
        ]
        sorted_prices = transformer.sort_by_date(prices)
        assert sorted_prices[0].date == date(2024, 1, 2)
        assert sorted_prices[1].date == date(2024, 1, 5)

    def test_transform_filters_by_date_range(self, transformer):
        prices = [
            PriceData(
                ticker="AAPL",
                date=date(2024, 1, 2),
                open=185.0,
                high=186.0,
                low=184.0,
                close=185.5,
                adjusted_close=185.5,
                volume=50000,
            ),
            PriceData(
                ticker="AAPL",
                date=date(2024, 1, 10),
                open=190.0,
                high=191.0,
                low=189.0,
                close=190.5,
                adjusted_close=190.5,
                volume=100000,
            ),
        ]
        filtered = transformer.filter_by_date_range(
            prices,
            start_date=date(2024, 1, 5),
            end_date=date(2024, 1, 15),
        )
        assert len(filtered) == 1
        assert filtered[0].date == date(2024, 1, 10)

    def test_transform_to_dataframe(self, transformer, sample_price_data):
        df = transformer.transform_to_dataframe(sample_price_data)
        assert len(df) == 2
        assert "ticker" in df.columns
        assert "close" in df.columns
        assert df.loc[0, "ticker"] == "AAPL"

    def test_validate_price_consistency(self, transformer):
        from src.utils.validators import Validator

        validator = Validator()
        result = validator.validate_price_consistency(
            open_price=100.0,
            high_price=110.0,
            low_price=90.0,
            close_price=105.0,
        )
        assert result.is_valid

    def test_invalid_price_consistency(self, transformer):
        from src.utils.validators import Validator

        validator = Validator()
        result = validator.validate_price_consistency(
            open_price=100.0,
            high_price=90.0,
            low_price=110.0,
            close_price=105.0,
        )
        assert not result.is_valid
