"""Shared HTTP utilities with rate limiting."""

from __future__ import annotations

import asyncio
import time
from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential


class RateLimitedClient:
    def __init__(self, user_agent: str, delay_sec: float = 1.0, timeout: float = 15.0):
        self.delay_sec = delay_sec
        self._last_request = 0.0
        self._client = httpx.Client(
            headers={"User-Agent": user_agent},
            timeout=timeout,
            follow_redirects=True,
        )

    def _wait(self) -> None:
        elapsed = time.monotonic() - self._last_request
        if elapsed < self.delay_sec:
            time.sleep(self.delay_sec - elapsed)
        self._last_request = time.monotonic()

    @retry(stop=stop_after_attempt(2), wait=wait_exponential(min=1, max=5))
    def get(self, url: str, **kwargs: Any) -> httpx.Response:
        self._wait()
        resp = self._client.get(url, **kwargs)
        resp.raise_for_status()
        return resp

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    def get_text(self, url: str, **kwargs: Any) -> str:
        return self.get(url, **kwargs).text

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> RateLimitedClient:
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()


async def async_get(url: str, user_agent: str, timeout: float = 30.0) -> str:
    async with httpx.AsyncClient(
        headers={"User-Agent": user_agent},
        timeout=timeout,
        follow_redirects=True,
    ) as client:
        resp = await client.get(url)
        resp.raise_for_status()
        return resp.text
