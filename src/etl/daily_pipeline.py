"""ETL pipelines for daily updates and historical backfill."""

import asyncio
import logging
from dataclasses import dataclass
from datetime import date, datetime
from typing import Dict, List, Optional, Tuple

from src.config import settings
from src.data.fetchers.yfinance_fetcher import YFinanceFetcher
from src.data.transformers.price_transformer import PriceTransformer
from src.database.connection import get_async_session, get_async_engine
from src.database.models import Asset, DailyPrice, EtlJob, TickerStatus
from src.monitoring.alerting import AlertManager
from src.monitoring.logger import get_logger
from src.monitoring.metrics import MetricsCollector

logger = get_logger(__name__)


@dataclass
class ETLResult:
    success: bool
    records_processed: int
    records_inserted: int
    records_failed: int
    errors: List[str]
    duration_seconds: float


class DailyPipeline:
    def __init__(self):
        self.fetcher = YFinanceFetcher(
            requests_per_minute=settings.yfinance_requests_per_minute,
            timeout=settings.yfinance_timeout,
            max_retries=settings.max_retries,
        )
        self.transformer = PriceTransformer()
        self.alert_manager = AlertManager()
        self.metrics = MetricsCollector()

    async def run(self, trading_date: Optional[date] = None) -> ETLResult:
        start_time = datetime.utcnow()
        job_id = None

        if trading_date is None:
            trading_date = self._get_last_trading_day()

        logger.info(f"Starting daily pipeline for {trading_date}")

        try:
            async with get_async_session() as session:
                job_id = await self._create_job(session, "daily_update", trading_date)

                active_tickers = await self._get_active_tickers(session)
                logger.info(f"Processing {len(active_tickers)} active tickers")

                self.metrics.set_active_tickers(len(active_tickers))

                results = await self._process_tickers(
                    session, active_tickers, trading_date
                )

                success_count = sum(1 for r in results if r[1] > 0)
                failure_count = len(results) - success_count
                total_processed = sum(r[0] for r in results)
                total_inserted = sum(r[1] for r in results)
                total_failed = sum(r[2] for r in results)

                await self._update_job(
                    session,
                    job_id,
                    "completed" if failure_count == 0 else "partial",
                    total_processed,
                    total_inserted,
                    total_failed,
                )

                await self._update_ticker_statuses(session, results)

                duration = (datetime.utcnow() - start_time).total_seconds()

                if failure_count > 0 or settings.alert_on_partial_success:
                    await self.alert_manager.send_alert(
                        title=f"Daily Update {'Completed' if failure_count == 0 else 'Partial'}",
                        message=f"Date: {trading_date}\n"
                                f"Processed: {total_processed}\n"
                                f"Inserted: {total_inserted}\n"
                                f"Failed: {total_failed}\n"
                                f"Duration: {duration:.2f}s",
                        success=(failure_count == 0),
                    )

                self.metrics.record_etl_run(
                    job_type="daily_update",
                    records_processed=total_processed,
                    records_inserted=total_inserted,
                    records_failed=total_failed,
                    duration=duration,
                )

                return ETLResult(
                    success=(failure_count == 0),
                    records_processed=total_processed,
                    records_inserted=total_inserted,
                    records_failed=total_failed,
                    errors=[],
                    duration_seconds=duration,
                )

        except Exception as e:
            logger.error(f"Daily pipeline failed: {e}")
            duration = (datetime.utcnow() - start_time).total_seconds()

            if job_id:
                try:
                    async with get_async_session() as session:
                        await self._update_job(
                            session, job_id, "failed", 0, 0, 0, str(e)
                        )
                except Exception:
                    pass

            await self.alert_manager.send_alert(
                title="Daily Update Failed",
                message=f"Error: {str(e)}\nDuration: {duration:.2f}s",
                success=False,
            )

            return ETLResult(
                success=False,
                records_processed=0,
                records_inserted=0,
                records_failed=0,
                errors=[str(e)],
                duration_seconds=duration,
            )

    async def _process_tickers(
        self,
        session,
        tickers: List[str],
        trading_date: date,
    ) -> List[Tuple[int, int, int]]:
        results = []
        chunk_size = settings.chunk_size
        chunks = [tickers[i:i + chunk_size] for i in range(0, len(tickers), chunk_size)]

        for chunk_num, chunk in enumerate(chunks):
            logger.info(f"Processing chunk {chunk_num + 1}/{len(chunks)} ({len(chunk)} tickers)")

            try:
                prices = await self.fetcher.download_and_save_batch(
                    tickers=chunk,
                    start_date=trading_date,
                    end_date=trading_date,
                    progress=False,
                )

                processed = 0
                inserted = 0
                failed = 0

                for ticker, price_list in prices.items():
                    if price_list:
                        transformed = self.transformer.transform(price_list)
                        cleaned = self.transformer.remove_duplicates(transformed)

                        for price in cleaned:
                            try:
                                asset = await self._get_or_create_asset(session, ticker)
                                await self._upsert_price(session, asset.id, price)
                                inserted += 1
                            except Exception as e:
                                logger.error(f"Error inserting {ticker}: {e}")
                                failed += 1

                        processed += 1
                    else:
                        failed += 1

                results.append((processed, inserted, failed))

            except Exception as e:
                logger.error(f"Error processing chunk {chunk_num}: {e}")
                results.append((0, 0, len(chunk)))

        return results

    async def _get_active_tickers(self, session) -> List[str]:
        from sqlalchemy import select
        result = await session.execute(
            select(Asset.ticker).where(Asset.is_active == True)
        )
        return [row[0] for row in result.fetchall()]

    async def _get_or_create_asset(self, session, ticker: str) -> Asset:
        from sqlalchemy import select
        result = await session.execute(
            select(Asset).where(Asset.ticker == ticker)
        )
        asset = result.scalar_one_or_none()

        if asset is None:
            info = await self.fetcher.get_ticker_info(ticker)
            asset = Asset(
                ticker=ticker,
                name=info.get("name", ticker),
                asset_type="stock",
                exchange=info.get("exchange", "UNKNOWN"),
                country="US",
            )
            session.add(asset)
            await session.flush()

        return asset

    async def _upsert_price(self, session, asset_id: int, price):
        from sqlalchemy import select
        from sqlalchemy.dialects.postgresql import insert

        stmt = insert(DailyPrice).values(
            asset_id=asset_id,
            price_date=price.date,
            open_price=price.open,
            high_price=price.high,
            low_price=price.low,
            close_price=price.close,
            adjusted_close=price.adjusted_close,
            volume=price.volume,
            dividend_amount=price.dividends,
            split_ratio=price.splits,
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=["asset_id", "price_date"],
            set_={
                "open_price": stmt.excluded.open_price,
                "high_price": stmt.excluded.high_price,
                "low_price": stmt.excluded.low_price,
                "close_price": stmt.excluded.close_price,
                "adjusted_close": stmt.excluded.adjusted_close,
                "volume": stmt.excluded.volume,
                "updated_at": datetime.utcnow(),
            },
        )
        await session.execute(stmt)

    async def _create_job(self, session, job_type: str, trading_date: date) -> int:
        job = EtlJob(
            job_type=job_type,
            status="running",
            start_time=datetime.utcnow(),
        )
        session.add(job)
        await session.flush()
        return job.id

    async def _update_job(
        self,
        session,
        job_id: int,
        status: str,
        processed: int,
        inserted: int,
        failed: int,
        error_summary: Optional[str] = None,
    ):
        from sqlalchemy import select
        result = await session.execute(
            select(EtlJob).where(EtlJob.id == job_id)
        )
        job = result.scalar_one_or_none()
        if job:
            job.status = status
            job.end_time = datetime.utcnow()
            job.records_processed = processed
            job.records_inserted = inserted
            job.records_failed = failed
            job.error_summary = error_summary

    async def _update_ticker_statuses(self, session, results: List[Tuple]):
        """Update ticker status tracking (placeholder for future implementation)."""
        # TODO: Implement ticker status updates based on results
        # This would track last successful fetch, consecutive failures, etc.
        pass

    def _get_last_trading_day(self) -> date:
        today = date.today()
        if today.weekday() >= 5:
            from datetime import timedelta
            days_back = today.weekday() - 4
            today = today - timedelta(days=days_back)
        return today


class BackfillOrchestrator:
    def __init__(self):
        self.fetcher = YFinanceFetcher(
            requests_per_minute=settings.yfinance_requests_per_minute,
            timeout=settings.yfinance_timeout,
            max_retries=settings.max_retries,
        )
        self.transformer = PriceTransformer()
        self.alert_manager = AlertManager()

    async def run_full_backfill(self, start_year: Optional[int] = None) -> ETLResult:
        import boto3

        if start_year is None:
            start_year = settings.backfill_start_year

        logger.info(f"Starting full backfill from {start_year}")

        lambda_client = boto3.client("lambda")

        tickers = self._get_all_tickers()
        chunks = self._create_chunks(tickers)

        results = []
        for chunk_info in chunks:
            try:
                response = lambda_client.invoke(
                    FunctionName=f"{settings.project_name}-backfill",
                    InvocationType="Event",
                    Payload=f'{{"chunk": {chunk_info}, "start_year": {start_year}}}',
                )
                logger.info(f"Invoked backfill for chunk: {chunk_info}")
                results.append({"status": "invoked", "chunk": chunk_info})

            except Exception as e:
                logger.error(f"Failed to invoke chunk {chunk_info}: {e}")
                results.append({"status": "failed", "chunk": chunk_info, "error": str(e)})

        return ETLResult(
            success=all(r["status"] == "invoked" for r in results),
            records_processed=len(tickers),
            records_inserted=0,
            records_failed=sum(1 for r in results if r["status"] == "failed"),
            errors=[r.get("error") for r in results if "error" in r],
            duration_seconds=0,
        )

    def _get_all_tickers(self) -> List[str]:
        from src.data.ticker_lists.tickers import get_ticker_symbols
        return get_ticker_symbols()

    def _create_chunks(self, tickers: List[str]) -> List[Dict]:
        chunk_size = settings.chunk_size
        chunks = []
        for i in range(0, len(tickers), chunk_size):
            chunk = {
                "start_index": i,
                "end_index": min(i + chunk_size, len(tickers)),
                "tickers": tickers[i:i + chunk_size],
            }
            chunks.append(chunk)
        return chunks
