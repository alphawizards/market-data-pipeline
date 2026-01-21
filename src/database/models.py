"""SQLAlchemy ORM models for market data."""

from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    BigInteger,
    UniqueConstraint,
    Index,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid

from src.database.connection import Base


class Asset(Base):
    __tablename__ = "assets"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String(20), unique=True, nullable=False, index=True)
    name = Column(String(500))
    asset_type = Column(String(20), nullable=False)
    exchange = Column(String(20), nullable=False)
    currency = Column(String(10), default="USD")
    country = Column(String(10), nullable=False)
    is_active = Column(Boolean, default=True)
    sector = Column(String(100))
    industry = Column(String(200))
    market_cap = Column(BigInteger)
    list_status = Column(String(10), default="active")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    prices = relationship("DailyPrice", back_populates="asset", lazy="dynamic")


class DailyPrice(Base):
    __tablename__ = "daily_prices"

    id = Column(Integer, primary_key=True, autoincrement=True)
    asset_id = Column(Integer, ForeignKey("assets.id"), nullable=False)
    price_date = Column(Date, nullable=False)
    open_price = Column(Float(18))
    high_price = Column(Float(18))
    low_price = Column(Float(18))
    close_price = Column(Float(18))
    adjusted_close = Column(Float(18))
    volume = Column(BigInteger)
    trading_volume = Column(Float(20))
    dividend_amount = Column(Float(12), default=0)
    split_ratio = Column(Float(8), default=1)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    asset = relationship("Asset", back_populates="prices")

    __table_args__ = (
        UniqueConstraint("asset_id", "price_date", name="uq_asset_date"),
        Index("idx_daily_prices_asset_date", "asset_id", "price_date"),
        Index("idx_daily_prices_date", "price_date"),
    )


class EtlJob(Base):
    __tablename__ = "etl_jobs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    job_type = Column(String(50), nullable=False)
    status = Column(String(20), nullable=False)
    start_time = Column(DateTime, default=datetime.utcnow)
    end_time = Column(DateTime)
    records_processed = Column(Integer, default=0)
    records_inserted = Column(Integer, default=0)
    records_failed = Column(Integer, default=0)
    error_summary = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index("idx_etl_jobs_type_status", "job_type", "status"),
        Index("idx_etl_jobs_start_time", "start_time"),
    )


class TickerStatus(Base):
    __tablename__ = "ticker_status"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String(20), unique=True, nullable=False)
    asset_id = Column(Integer, ForeignKey("assets.id"))
    last_price_date = Column(Date)
    last_success = Column(DateTime)
    last_attempt = Column(DateTime)
    consecutive_failures = Column(Integer, default=0)
    status = Column(String(20), default="pending")
    error_message = Column(Text)

    __table_args__ = (
        Index("idx_ticker_status_ticker", "ticker"),
        Index("idx_ticker_status_status", "status"),
    )


def create_asset(
    ticker: str,
    name: str,
    asset_type: str,
    exchange: str,
    country: str,
    currency: str = "USD",
    sector: Optional[str] = None,
    industry: Optional[str] = None,
    market_cap: Optional[int] = None,
) -> Asset:
    return Asset(
        ticker=ticker,
        name=name,
        asset_type=asset_type,
        exchange=exchange,
        country=country,
        currency=currency,
        sector=sector,
        industry=industry,
        market_cap=market_cap,
    )


def create_daily_price(
    asset_id: int,
    price_date: date,
    open_price: Optional[float] = None,
    high_price: Optional[float] = None,
    low_price: Optional[float] = None,
    close_price: Optional[float] = None,
    adjusted_close: Optional[float] = None,
    volume: Optional[int] = None,
    dividend_amount: float = 0,
    split_ratio: float = 1,
) -> DailyPrice:
    return DailyPrice(
        asset_id=asset_id,
        price_date=price_date,
        open_price=open_price,
        high_price=high_price,
        low_price=low_price,
        close_price=close_price,
        adjusted_close=adjusted_close,
        volume=volume,
        dividend_amount=dividend_amount,
        split_ratio=split_ratio,
    )
