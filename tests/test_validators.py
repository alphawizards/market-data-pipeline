"""Tests for validators."""

import pytest
from datetime import date
from src.utils.validators import Validator, DataValidator, ValidationResult


class TestValidator:
    def test_validate_ticker_valid(self):
        result = Validator.validate_ticker("AAPL")
        assert result.is_valid
        assert len(result.errors) == 0

    def test_validate_ticker_empty(self):
        result = Validator.validate_ticker("")
        assert not result.is_valid

    def test_validate_ticker_too_long(self):
        result = Validator.validate_ticker("A" * 25)
        assert not result.is_valid

    def test_validate_ticker_invalid_chars(self):
        result = Validator.validate_ticker("AAPL@")
        assert not result.is_valid

    def test_validate_date_valid_string(self):
        result = Validator.validate_date("2024-01-15")
        assert result.is_valid

    def test_validate_date_valid_date(self):
        result = Validator.validate_date(date(2024, 1, 15))
        assert result.is_valid

    def test_validate_date_invalid_format(self):
        result = Validator.validate_date("15-01-2024")
        assert not result.is_valid

    def test_validate_price_valid(self):
        result = Validator.validate_price(150.50, "close")
        assert result.is_valid

    def test_validate_price_negative(self):
        result = Validator.validate_price(-100.0, "close")
        assert not result.is_valid

    def test_validate_price_none(self):
        result = Validator.validate_price(None, "close")
        assert result.is_valid

    def test_validate_asset_type_valid(self):
        result = Validator.validate_asset_type("stock")
        assert result.is_valid

    def test_validate_asset_type_invalid(self):
        result = Validator.validate_asset_type("crypto")
        assert not result.is_valid

    def test_validate_exchange_valid(self):
        result = Validator.validate_exchange("NASDAQ")
        assert result.is_valid

    def test_validate_exchange_unknown_warning(self):
        result = Validator.validate_exchange("TEST")
        assert len(result.warnings) > 0

    def test_validate_country_valid(self):
        result = Validator.validate_country("US")
        assert result.is_valid

    def test_validate_country_invalid(self):
        result = Validator.validate_country("UK")
        assert not result.is_valid


class TestDataValidator:
    @pytest.fixture
    def validator(self):
        return DataValidator()

    def test_validate_price_record_valid(self, validator):
        data = {
            "ticker": "AAPL",
            "date": "2024-01-15",
            "open": 185.50,
            "high": 187.20,
            "low": 185.10,
            "close": 186.80,
            "volume": 50000000,
        }
        result = validator.validate_price_record(data)
        assert result.is_valid

    def test_validate_price_record_invalid_ticker(self, validator):
        data = {
            "ticker": "",
            "date": "2024-01-15",
            "close": 186.80,
        }
        result = validator.validate_price_record(data)
        assert not result.is_valid

    def test_validate_price_record_invalid_date(self, validator):
        data = {
            "ticker": "AAPL",
            "date": "invalid",
            "close": 186.80,
        }
        result = validator.validate_price_record(data)
        assert not result.is_valid

    def test_validate_asset_record_valid(self, validator):
        data = {
            "ticker": "AAPL",
            "asset_type": "stock",
            "exchange": "NASDAQ",
            "country": "US",
        }
        result = validator.validate_asset_record(data)
        assert result.is_valid
