"""Backfill orchestration script."""

import asyncio
import logging
import sys
from datetime import datetime

sys.path.insert(0, "/var/task/src")

from src.config import settings
from src.etl.backfill_orchestrator import BackfillOrchestrator

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def run_backfill():
    orchestrator = BackfillOrchestrator()

    print("Market Data Pipeline - Historical Backfill")
    print("=" * 50)

    tickers = orchestrator._get_all_tickers()
    chunks = orchestrator._create_chunks(tickers)

    print(f"Total tickers: {len(tickers)}")
    print(f"Chunk size: {settings.chunk_size}")
    print(f"Total chunks: {len(chunks)}")
    print(f"Start year: {settings.backfill_start_year}")
    print(f"Parallel chunks: {settings.parallel_chunks}")
    print()

    if len(chunks) > 50:
        print("Warning: Large number of chunks. This will invoke many Lambda functions.")
        response = input("Continue? (yes/no): ")
        if response.lower() != "yes":
            print("Aborted")
            return

    print("Invoking backfill Lambda for each chunk...")
    result = await orchestrator.run_full_backfill()

    print("\nBackfill initiated:")
    print(f"  Success: {result['success']}")
    print(f"  Total chunks: {result['total_chunks']}")
    print(f"  Invoked: {result['invoked']}")
    print(f"  Failed: {result['failed']}")

    if result['chunk_results']:
        print("\nChunk status:")
        for r in result['chunk_results'][:10]:
            status = r.get('status', 'unknown')
            chunk = r.get('chunk', {})
            print(f"  {chunk.get('start_index', '?')}-{chunk.get('end_index', '?')}: {status}")

        if len(result['chunk_results']) > 10:
            print(f"  ... and {len(result['chunk_results']) - 10} more")


def main():
    start_time = datetime.utcnow()
    asyncio.run(run_backfill())
    duration = (datetime.utcnow() - start_time).total_seconds()
    print(f"\nScript duration: {duration:.2f} seconds")


if __name__ == "__main__":
    main()
