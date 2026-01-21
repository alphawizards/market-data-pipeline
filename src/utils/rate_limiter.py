"""Rate limiting for API requests."""

import asyncio
import time
from dataclasses import dataclass
from typing import Optional

from src.monitoring.logger import get_logger

logger = get_logger(__name__)


@dataclass
class RateLimitConfig:
    requests_per_minute: int = 60
    burst_limit: int = 10


class RateLimiter:
    def __init__(self, requests_per_minute: int = 60, burst_limit: int = 10):
        self.requests_per_minute = requests_per_minute
        self.burst_limit = burst_limit
        self.tokens = burst_limit
        self.last_update = time.time()
        self._lock = asyncio.Lock()

    async def acquire(self):
        async with self._lock:
            now = time.time()
            time_passed = now - self.last_update
            self.last_update = now

            self.tokens = min(
                self.burst_limit,
                self.tokens + time_passed * (self.requests_per_minute / 60),
            )

            if self.tokens < 1:
                wait_time = (1 - self.tokens) / (self.requests_per_minute / 60)
                logger.debug(f"Rate limit reached, waiting {wait_time:.2f} seconds")
                await asyncio.sleep(wait_time)
                self.tokens = 0
            else:
                self.tokens -= 1

    def get_remaining_tokens(self) -> float:
        return self.tokens

    def get_reset_time(self) -> float:
        if self.tokens >= self.burst_limit:
            return 0
        return (self.burst_limit - self.tokens) / (self.requests_per_minute / 60)


class TokenBucket:
    def __init__(
        self,
        capacity: int,
        refill_rate: float,
        initial_tokens: Optional[int] = None,
    ):
        self.capacity = capacity
        self.refill_rate = refill_rate
        self.tokens = initial_tokens if initial_tokens is not None else capacity
        self.last_refill = time.time()
        self._lock = asyncio.Lock()

    async def consume(self, tokens: int = 1) -> bool:
        async with self._lock:
            self._refill()

            if self.tokens >= tokens:
                self.tokens -= tokens
                return True
            return False

    def _refill(self):
        now = time.time()
        time_passed = now - self.last_refill
        self.last_refill = now

        self.tokens = min(
            self.capacity,
            self.tokens + time_passed * self.refill_rate,
        )

    def get_tokens(self) -> float:
        self._refill()
        return self.tokens
