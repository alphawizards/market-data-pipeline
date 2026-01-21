"""Retry logic with exponential backoff."""

import asyncio
import functools
import logging
from datetime import datetime
from typing import Any, Callable, Optional, Type

from tenacity import (
    after_log,
    before_log,
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)

from src.monitoring.logger import get_logger

logger = logging.getLogger(__name__)


def with_retry(
    max_attempts: int = 3,
    min_wait: float = 1,
    max_wait: float = 60,
    backoff_factor: float = 2,
    exceptions: tuple = (ConnectionError, TimeoutError, OSError),
):
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs) -> Any:
            @retry(
                stop=stop_after_attempt(max_attempts),
                wait=wait_exponential(multiplier=backoff_factor, min=min_wait, max=max_wait),
                retry=retry_if_exception_type(exceptions),
                before_sleep=before_log(logger, logging.WARNING),
                after_sleep=after_log(logger, logging.WARNING),
            )
            async def _run():
                return await func(*args, **kwargs)

            return await _run()

        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs) -> Any:
            @retry(
                stop=stop_after_attempt(max_attempts),
                wait=wait_exponential(multiplier=backoff_factor, min=min_wait, max=max_wait),
                retry=retry_if_exception_type(exceptions),
                before_sleep=before_log(logger, logging.WARNING),
                after_sleep=after_log(logger, logging.WARNING),
            )
            def _run():
                return func(*args, **kwargs)

            return _run()

        return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper

    return decorator


class RetryConfig:
    def __init__(
        self,
        max_attempts: int = 3,
        min_wait: float = 1,
        max_wait: float = 60,
        backoff_factor: float = 2,
        exceptions: tuple = (ConnectionError, TimeoutError),
    ):
        self.max_attempts = max_attempts
        self.min_wait = min_wait
        self.max_wait = max_wait
        self.backoff_factor = backoff_factor
        self.exceptions = exceptions

    def get_tenacity_config(self):
        return {
            "stop": stop_after_attempt(self.max_attempts),
            "wait": wait_exponential(
                multiplier=self.backoff_factor,
                min=self.min_wait,
                max=self.max_wait,
            ),
            "retry": retry_if_exception_type(self.exceptions),
        }


class RetryableError(Exception):
    def __init__(self, message: str, attempt: int):
        super().__init__(message)
        self.attempt = attempt
        self.timestamp = datetime.utcnow()


class NonRetryableError(Exception):
    pass
