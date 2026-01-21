"""Prometheus metrics for monitoring pipeline performance."""

import time
from contextlib import contextmanager
from datetime import datetime
from typing import Optional

from prometheus_client import Counter, Gauge, Histogram, Info, start_http_server

from src.config import settings

START_TIME = time.time()
INFO = Info("market_data_pipeline", "Market Data Pipeline information")

ETL_RUNS_TOTAL = Counter(
    "etl_runs_total",
    "Total number of ETL runs",
    ["job_type", "status"],
)

ETL_RECORDS_PROCESSED = Counter(
    "etl_records_processed_total",
    "Total number of records processed",
    ["job_type"],
)

ETL_RECORDS_INSERTED = Counter(
    "etl_records_inserted_total",
    "Total number of records inserted",
    ["job_type"],
)

ETL_RECORDS_FAILED = Counter(
    "etl_records_failed_total",
    "Total number of failed records",
    ["job_type"],
)

ETL_DURATION_SECONDS = Histogram(
    "etl_duration_seconds",
    "ETL run duration in seconds",
    ["job_type"],
    buckets=[10, 30, 60, 120, 300, 600, 900, 1800],
)

ACTIVE_TICKERS = Gauge(
    "active_tickers",
    "Number of active tickers being processed",
)

TICKERS_PROCESSED = Gauge(
    "tickers_processed",
    "Number of tickers processed in current run",
)

PRICES_FETCHED = Counter(
    "prices_fetched_total",
    "Total number of prices fetched from yfinance",
)

PRICES_INSERTED = Counter(
    "prices_inserted_total",
    "Total number of prices inserted into database",
)

ALERTS_SENT = Counter(
    "alerts_sent_total",
    "Total number of alerts sent",
    ["severity", "success"],
)

DATABASE_CONNECTIONS = Gauge(
    "database_connections",
    "Number of active database connections",
)


class MetricsCollector:
    def __init__(self):
        self._start_time = None

    def set_project_info(self):
        INFO.info({
            "version": "1.0.0",
            "environment": settings.environment,
            "project_name": settings.project_name,
        })

    def record_etl_run(
        self,
        job_type: str,
        records_processed: int,
        records_inserted: int,
        records_failed: int,
        duration: float,
    ):
        status = "success" if records_failed == 0 else ("partial" if records_inserted > 0 else "failed")

        ETL_RUNS_TOTAL.labels(job_type=job_type, status=status).inc()
        ETL_RECORDS_PROCESSED.labels(job_type=job_type).inc(records_processed)
        ETL_RECORDS_INSERTED.labels(job_type=job_type).inc(records_inserted)
        ETL_RECORDS_FAILED.labels(job_type=job_type).inc(records_failed)
        ETL_DURATION_SECONDS.labels(job_type=job_type).observe(duration)

    def set_active_tickers(self, count: int):
        ACTIVE_TICKERS.set(count)

    def set_tickers_processed(self, count: int):
        TICKERS_PROCESSED.set(count)

    def increment_prices_fetched(self, count: int = 1):
        PRICES_FETCHED.inc(count)

    def increment_prices_inserted(self, count: int = 1):
        PRICES_INSERTED.inc(count)

    def record_alert(self, severity: str, success: bool):
        ALERTS_SENT.labels(severity=severity, success=str(success)).inc()

    def set_database_connections(self, count: int):
        DATABASE_CONNECTIONS.set(count)

    @contextmanager
    def track_duration(self, job_type: str):
        start = time.time()
        try:
            yield
        finally:
            duration = time.time() - start
            ETL_DURATION_SECONDS.labels(job_type=job_type).observe(duration)

    def get_summary(self) -> dict:
        return {
            "uptime_seconds": time.time() - START_TIME,
            "active_tickers": ACTIVE_TICKERS._value.get() if hasattr(ACTIVE_TICKERS, '_value') else 0,
            "total_etl_runs": sum(ETL_RUNS_TOTAL._metrics.values()) if hasattr(ETL_RUNS_TOTAL, '_metrics') else 0,
            "total_prices_fetched": sum(PRICES_FETCHED._metrics.values()) if hasattr(PRICES_FETCHED, '_metrics') else 0,
            "total_prices_inserted": sum(PRICES_INSERTED._metrics.values()) if hasattr(PRICES_INSERTED, '_metrics') else 0,
        }


def start_metrics_server(port: int = 9090):
    start_http_server(port)
    print(f"Metrics server started on port {port}")
