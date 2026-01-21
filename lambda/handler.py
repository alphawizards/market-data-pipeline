"""Lambda handler for AWS Lambda deployment."""

import asyncio
import json
import logging
import os
import sys
from datetime import datetime
from typing import Any, Dict

# Add src to path
sys.path.insert(0, "/var/task/src")

from src.config import settings
from src.database.connection import close_database, init_database
from src.etl.daily_pipeline import DailyPipeline
from src.etl.backfill_orchestrator import BackfillOrchestrator
from src.monitoring.logger import get_logger

logger = get_logger(__name__)


async def run_daily_update(event: Dict[str, Any]) -> Dict[str, Any]:
    pipeline = DailyPipeline()

    trading_date_str = event.get("date")
    if trading_date_str:
        from datetime import datetime
        trading_date = datetime.strptime(trading_date_str, "%Y-%m-%d").date()
    else:
        trading_date = None

    result = await pipeline.run(trading_date=trading_date)

    return {
        "statusCode": 200 if result.success else 400,
        "body": {
            "success": result.success,
            "records_processed": result.records_processed,
            "records_inserted": result.records_inserted,
            "records_failed": result.records_failed,
            "duration_seconds": result.duration_seconds,
            "errors": result.errors,
        },
    }


async def run_backfill_chunk(event: Dict[str, Any]) -> Dict[str, Any]:
    orchestrator = BackfillOrchestrator()

    chunk = event.get("chunk", {})
    tickers = chunk.get("tickers", [])
    start_year = event.get("start_year", 1985)

    if not tickers:
        return {
            "statusCode": 400,
            "body": {"error": "No tickers provided in chunk"},
        }

    result = await orchestrator.run_chunk_backfill(tickers=tickers, start_year=start_year)

    return {
        "statusCode": 200 if result.get("success") else 400,
        "body": result,
    }


async def run_backfill_orchestrator(event: Dict[str, Any]) -> Dict[str, Any]:
    orchestrator = BackfillOrchestrator()

    start_year = event.get("start_year", 1985)
    parallel_chunks = event.get("parallel_chunks", settings.parallel_chunks)

    result = await orchestrator.run_full_backfill(
        start_year=start_year,
        parallel_chunks=parallel_chunks,
    )

    return {
        "statusCode": 200 if result.get("success") else 400,
        "body": result,
    }


def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    job_type = event.get("job_type", "daily_update")

    logger.info(f"Lambda invoked with job_type: {job_type}")

    try:
        if job_type == "daily_update":
            result = asyncio.run(run_daily_update(event))
        elif job_type == "backfill":
            result = asyncio.run(run_backfill_orchestrator(event))
        elif job_type == "backfill_chunk":
            result = asyncio.run(run_backfill_chunk(event))
        else:
            return {
                "statusCode": 400,
                "body": {"error": f"Unknown job_type: {job_type}"},
            }

        return result

    except Exception as e:
        logger.error(f"Lambda execution failed: {e}", exc_info=True)
        return {
            "statusCode": 500,
            "body": {"error": str(e)},
        }


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Market Data Pipeline CLI")
    parser.add_argument(
        "command",
        choices=["daily-update", "backfill", "init-db"],
        help="Command to run",
    )
    parser.add_argument(
        "--date",
        type=str,
        help="Trading date (YYYY-MM-DD) for daily update",
    )
    parser.add_argument(
        "--start-year",
        type=int,
        default=1985,
        help="Start year for backfill",
    )

    args = parser.parse_args()

    if args.command == "init-db":
        asyncio.run(init_database())
        print("Database initialized")
    elif args.command == "daily-update":
        if args.date:
            from datetime import datetime
            trading_date = datetime.strptime(args.date, "%Y-%m-%d").date()
        else:
            trading_date = None

        result = asyncio.run(run_daily_update({"date": args.date}))
        print(f"Daily update completed: {result}")
    elif args.command == "backfill":
        result = asyncio.run(run_backfill_orchestrator({"start_year": args.start_year}))
        print(f"Backfill initiated: {result}")


if __name__ == "__main__":
    main()
