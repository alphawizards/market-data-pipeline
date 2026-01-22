"""Database connection management with async support."""

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator, Optional

from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session, sessionmaker, declarative_base

from src.config import settings

logger = logging.getLogger(__name__)

Base = declarative_base()

_engine = None
_async_engine = None
_SyncSessionLocal = None
_AsyncSessionLocal = None


def get_engine():
    global _engine
    if _engine is None:
        # Ensure URL uses sync psycopg2 driver
        sync_url = settings.database_url
        if "+asyncpg" in sync_url:
            sync_url = sync_url.replace("postgresql+asyncpg", "postgresql")
        _engine = create_engine(
            sync_url,
            pool_size=5,
            max_overflow=10,
            pool_pre_ping=True,
            pool_recycle=3600,
            echo=settings.log_level == "DEBUG",
        )
    return _engine


def get_async_engine():
    global _async_engine
    if _async_engine is None:
        # Ensure URL uses asyncpg driver
        db_url = settings.database_url
        if db_url.startswith("postgresql://"):
            db_url = db_url.replace("postgresql://", "postgresql+asyncpg://", 1)
        _async_engine = create_async_engine(
            db_url,
            pool_size=5,
            max_overflow=10,
            pool_pre_ping=True,
            pool_recycle=3600,
            echo=settings.log_level == "DEBUG",
        )
    return _async_engine


def get_session_local():
    global _SyncSessionLocal
    if _SyncSessionLocal is None:
        _SyncSessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=get_engine(),
        )
    return _SyncSessionLocal


def get_async_session_local():
    global _AsyncSessionLocal
    if _AsyncSessionLocal is None:
        _AsyncSessionLocal = async_sessionmaker(
            bind=get_async_engine(),
            class_=AsyncSession,
            expire_on_commit=False,
            autocommit=False,
            autoflush=False,
        )
    return _AsyncSessionLocal


@asynccontextmanager
async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    session_local = get_async_session_local()
    async with session_local() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


def get_sync_session() -> Session:
    session_local = get_session_local()
    return session_local()


async def init_database():
    from src.database.models import Asset, DailyPrice, EtlJob, TickerStatus

    engine = get_engine()
    async_engine = get_async_engine()

    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    logger.info("Database initialized successfully")


async def close_database():
    if _async_engine is not None:
        await _async_engine.dispose()
    if _engine is not None:
        _engine.dispose()
    logger.info("Database connections closed")
