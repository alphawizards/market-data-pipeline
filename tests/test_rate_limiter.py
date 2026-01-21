"""Tests for rate limiter."""

import asyncio
import pytest
import time
from src.utils.rate_limiter import RateLimiter, TokenBucket


class TestRateLimiter:
    @pytest.fixture
    def limiter(self):
        return RateLimiter(requests_per_minute=60, burst_limit=10)

    @pytest.mark.asyncio
    async def test_acquire_tokens(self, limiter):
        await limiter.acquire()
        assert limiter.get_remaining_tokens() < 10

    @pytest.mark.asyncio
    async def test_rate_limiting(self, limiter):
        start = time.time()
        for _ in range(15):
            await limiter.acquire()
        elapsed = time.time() - start
        assert elapsed >= 1.0

    def test_get_remaining_tokens(self, limiter):
        tokens = limiter.get_remaining_tokens()
        assert 0 <= tokens <= limiter.burst_limit


class TestTokenBucket:
    @pytest.fixture
    def bucket(self):
        return TokenBucket(capacity=10, refill_rate=5.0)

    @pytest.mark.asyncio
    async def test_consume_tokens(self, bucket):
        result = await bucket.consume(5)
        assert result is True
        assert bucket.get_tokens() == 5

    @pytest.mark.asyncio
    async def test_consume_exceeds_capacity(self, bucket):
        result = await bucket.consume(15)
        assert result is False

    @pytest.mark.asyncio
    async def test_refill(self, bucket):
        await bucket.consume(10)
        assert bucket.get_tokens() == 0
        await asyncio.sleep(0.5)
        tokens = bucket.get_tokens()
        assert tokens > 0
