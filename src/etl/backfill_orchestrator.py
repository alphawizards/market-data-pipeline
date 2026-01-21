"""Backfill orchestrator for historical data retrieval."""

import asyncio
import logging
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional

import boto3
from botocore.exceptions import ClientError

from src.config import settings
from src.data.fetchers.yfinance_fetcher import YFinanceFetcher
from src.data.transformers.price_transformer import PriceTransformer
from src.database.connection import get_async_session
from src.database.models import Asset, DailyPrice, EtlJob
from src.monitoring.alerting import AlertManager
from src.monitoring.logger import get_logger
from src.monitoring.metrics import MetricsCollector

logger = get_logger(__name__)


class BackfillOrchestrator:
    def __init__(self):
        self.fetcher = YFinanceFetcher(
            requests_per_minute=settings.yfinance_requests_per_minute,
            timeout=settings.yfinance_timeout,
            max_retries=settings.max_retries,
        )
        self.transformer = PriceTransformer()
        self.alert_manager = AlertManager()
        self.metrics = MetricsCollector()
        self._lambda_client = None

    @property
    def lambda_client(self):
        if self._lambda_client is None:
            self._lambda_client = boto3.client("lambda")
        return self._lambda_client

    async def run_full_backfill(
        self,
        start_year: Optional[int] = None,
        parallel_chunks: Optional[int] = None,
    ) -> Dict:
        if start_year is None:
            start_year = settings.backfill_start_year
        if parallel_chunks is None:
            parallel_chunks = settings.parallel_chunks

        logger.info(f"Starting full backfill from {start_year}")

        all_tickers = self._get_all_tickers()
        chunks = self._create_chunks(all_tickers)

        logger.info(f"Created {len(chunks)} chunks for {len(all_tickers)} tickers")

        invoked = 0
        failed = 0
        chunk_results = []

        for chunk_info in chunks:
            try:
                self._invoke_backfill_chunk(chunk_info, start_year)
                invoked += 1
                chunk_results.append({"status": "invoked", "chunk": chunk_info})

                if invoked % parallel_chunks == 0:
                    logger.info(f"Invoked {invoked}/{len(chunks)} chunks")
                    await asyncio.sleep(1)

            except ClientError as e:
                logger.error(f"Failed to invoke chunk {chunk_info['start_index']}-{chunk_info['end_index']}: {e}")
                failed += 1
                chunk_results.append({"status": "failed", "chunk": chunk_info, "error": str(e)})

        return {
            "success": failed == 0,
            "total_chunks": len(chunks),
            "invoked": invoked,
            "failed": failed,
            "chunk_results": chunk_results,
        }

    async def run_chunk_backfill(
        self,
        tickers: List[str],
        start_year: int,
        end_year: Optional[int] = None,
    ) -> Dict:
        start_time = datetime.utcnow()
        job_id = None

        if end_year is None:
            end_year = date.today().year

        logger.info(f"Backfilling {len(tickers)} tickers from {start_year} to {end_year}")

        try:
            async with get_async_session() as session:
                job_id = await self._create_job(session, "backfill", tickers)

                start_date = date(start_year, 1, 1)
                end_date = date(end_year, 12, 31)

                total_processed = 0
                total_inserted = 0
                total_failed = 0
                errors = []

                for ticker in tickers:
                    try:
                        prices = await self.fetcher.fetch_price_history(
                            ticker,
                            start_date=start_date,
                            end_date=end_date,
                        )

                        if prices:
                            transformed = self.transformer.transform(prices)
                            cleaned = self.transformer.remove_duplicates(transformed)

                            for price in cleaned:
                                try:
                                    asset = await self._get_or_create_asset(session, ticker)
                                    await self._upsert_price(session, asset.id, price)
                                    total_inserted += 1
                                except Exception as e:
                                    logger.error(f"Error inserting {ticker}: {e}")
                                    total_failed += 1

                            total_processed += 1
                        else:
                            total_failed += 1
                            errors.append(f"No data for {ticker}")

                    except Exception as e:
                        total_failed += 1
                        errors.append(f"{ticker}: {str(e)}")
                        logger.error(f"Error processing {ticker}: {e}")

                await self._update_job(
                    session,
                    job_id,
                    "completed" if total_failed == 0 else "partial",
                    total_processed,
                    total_inserted,
                    total_failed,
                    "\n".join(errors[:10]),
                )

                duration = (datetime.utcnow() - start_time).total_seconds()

                await self.alert_manager.send_alert(
                    title=f"Backfill Chunk Completed",
                    message=f"Tickers: {len(tickers)}\n"
                            f"Processed: {total_processed}\n"
                            f"Inserted: {total_inserted}\n"
                            f"Failed: {total_failed}\n"
                            f"Duration: {duration:.2f}s",
                    success=(total_failed == 0),
                )

                return {
                    "success": total_failed == 0,
                    "tickers_processed": total_processed,
                    "records_inserted": total_inserted,
                    "records_failed": total_failed,
                    "duration_seconds": duration,
                }

        except Exception as e:
            logger.error(f"Backfill chunk failed: {e}")
            duration = (datetime.utcnow() - start_time).total_seconds()

            return {
                "success": False,
                "error": str(e),
                "duration_seconds": duration,
            }

    def _invoke_backfill_chunk(self, chunk_info: Dict, start_year: int):
        payload = {
            "job_type": "backfill_chunk",
            "chunk": chunk_info,
            "start_year": start_year,
        }

        response = self.lambda_client.invoke(
            FunctionName=f"{settings.project_name}-backfill",
            InvocationType="Event",
            Payload=payload,
        )

        logger.debug(f"Invoked backfill chunk: {chunk_info['start_index']}-{chunk_info['end_index']}")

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

    async def _create_job(self, session, job_type: str, tickers: List[str]) -> int:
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
