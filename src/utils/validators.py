"""Data validation utilities."""

import re
from datetime import date, datetime
from typing import Any, Dict, List, Optional, Tuple, Type

from src.monitoring.logger import get_logger

logger = get_logger(__name__)


class ValidationResult:
    def __init__(self, is_valid: bool, errors: List[str] = [], warnings: List[str] = []):
        self.is_valid = is_valid
        self.errors = errors
        self.warnings = warnings

    def __bool__(self):
        return self.is_valid

    def add_error(self, error: str):
        self.errors.append(error)
        self.is_valid = False

    def add_warning(self, warning: str):
        self.warnings.append(warning)

    def merge(self, other: "ValidationResult"):
        self.is_valid = self.is_valid and other.is_valid
        self.errors.extend(other.errors)
        self.warnings.extend(other.warnings)


class Validator:
    @staticmethod
    def validate_ticker(ticker: str) -> ValidationResult:
        result = ValidationResult()

        if not ticker:
            result.add_error("Ticker cannot be empty")
            return result

        if len(ticker) > 20:
            result.add_error("Ticker must be 20 characters or less")

        if not re.match(r"^[A-Za-z0-9\.\-\=]+$", ticker):
            result.add_error("Ticker contains invalid characters")

        return result

    @staticmethod
    def validate_date(value: Any) -> ValidationResult:
        result = ValidationResult()

        if value is None:
            result.add_error("Date cannot be None")
            return result

        if isinstance(value, str):
            try:
                value = datetime.fromisoformat(value.replace("Z", "+00:00")).date()
            except ValueError:
                result.add_error(f"Invalid date format: {value}")
                return result

        if not isinstance(value, (date, datetime)):
            result.add_error(f"Invalid type for date: {type(value)}")
            return result

        return result

    @staticmethod
    def validate_price(value: Any, field_name: str = "price") -> ValidationResult:
        result = ValidationResult()

        if value is None:
            return result

        if not isinstance(value, (int, float)):
            result.add_error(f"{field_name} must be a number")
            return result

        if value < 0:
            result.add_error(f"{field_name} cannot be negative")

        if value > 1e12:
            result.add_warning(f"{field_name} seems unusually high: {value}")

        return result

    @staticmethod
    def validate_volume(value: Any) -> ValidationResult:
        result = ValidationResult()

        if value is None:
            return result

        if not isinstance(value, (int, float)):
            result.add_error("Volume must be an integer")
            return result

        if value < 0:
            result.add_error("Volume cannot be negative")

        if value > 1e12:
            result.add_warning("Volume seems unusually high")

        return result

    @staticmethod
    def validate_price_consistency(
        open_price: Optional[float],
        high_price: Optional[float],
        low_price: Optional[float],
        close_price: Optional[float],
    ) -> ValidationResult:
        result = ValidationResult()

        if all(v is None for v in [open_price, high_price, low_price, close_price]):
            return result

        if high_price is not None and low_price is not None:
            if high_price < low_price:
                result.add_error(f"High price ({high_price}) is less than low price ({low_price})")

        if open_price is not None and close_price is not None:
            change_pct = abs(close_price - open_price) / (open_price or 1) * 100
            if change_pct > 100:
                result.add_warning(f"Price change of {change_pct:.1f}% seems extreme")

        return result

    @staticmethod
    def validate_asset_type(asset_type: str) -> ValidationResult:
        result = ValidationResult()
        valid_types = ["stock", "etf", "commodity"]

        if asset_type not in valid_types:
            result.add_error(f"Invalid asset type: {asset_type}. Valid types: {valid_types}")

        return result

    @staticmethod
    def validate_exchange(exchange: str) -> ValidationResult:
        result = ValidationResult()
        valid_exchanges = ["NYSE", "NASDAQ", "AMEX", "ASX", "COMEX", "NYMEX", "CBOT", "ICE"]

        if exchange.upper() not in valid_exchanges:
            result.add_warning(f"Unknown exchange: {exchange}")

        return result

    @staticmethod
    def validate_country(country: str) -> ValidationResult:
        result = ValidationResult()
        valid_countries = ["US", "AU"]

        if country.upper() not in valid_countries:
            result.add_error(f"Invalid country: {country}. Valid countries: {valid_countries}")

        return result


class DataValidator:
    def __init__(self):
        self.validator = Validator()

    def validate_price_record(self, data: Dict[str, Any]) -> ValidationResult:
        result = ValidationResult()

        ticker = data.get("ticker")
        result_ticker = self.validator.validate_ticker(ticker)
        result.merge(result_ticker)

        price_date = data.get("date")
        result_date = self.validator.validate_date(price_date)
        result.merge(result_date)

        open_price = data.get("open")
        result_open = self.validator.validate_price(open_price, "open")
        result.merge(result_open)

        high_price = data.get("high")
        result_high = self.validator.validate_price(high_price, "high")
        result.merge(result_high)

        low_price = data.get("low")
        result_low = self.validator.validate_price(low_price, "low")
        result.merge(result_low)

        close_price = data.get("close")
        result_close = self.validator.validate_price(close_price, "close")
        result.merge(result_close)

        volume = data.get("volume")
        result_volume = self.validator.validate_volume(volume)
        result.merge(result_volume)

        consistency = self.validator.validate_price_consistency(
            open_price, high_price, low_price, close_price
        )
        result.merge(consistency)

        return result

    def validate_asset_record(self, data: Dict[str, Any]) -> ValidationResult:
        result = ValidationResult()

        ticker = data.get("ticker")
        result_ticker = self.validator.validate_ticker(ticker)
        result.merge(result_ticker)

        asset_type = data.get("asset_type")
        result_type = self.validator.validate_asset_type(asset_type)
        result.merge(result_type)

        exchange = data.get("exchange")
        result_exchange = self.validator.validate_exchange(exchange)
        result.merge(result_exchange)

        country = data.get("country")
        result_country = self.validator.validate_country(country)
        result.merge(result_country)

        return result
