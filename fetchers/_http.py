"""Shared HTTP helper with retries for all fetchers."""

from typing import Any

import httpx
from tenacity import (
    retry,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential,
)

from config import settings

HTTP_TOO_MANY_REQUESTS = 429
HTTP_SERVER_ERROR = 500


def _is_retryable(exc: BaseException) -> bool:
    """Retry network errors, 429 and 5xx; never other 4xx."""
    if isinstance(exc, httpx.RequestError):
        return True
    if isinstance(exc, httpx.HTTPStatusError):
        code = exc.response.status_code
        return code == HTTP_TOO_MANY_REQUESTS or code >= HTTP_SERVER_ERROR
    return False


@retry(
    wait=wait_exponential(multiplier=settings.retry_base_delay, min=1, max=10),
    stop=stop_after_attempt(settings.max_retries),
    retry=retry_if_exception(_is_retryable),
    reraise=True,
)
async def request_with_retry(
    client: httpx.AsyncClient, method: str, url: str, **kwargs: Any
) -> httpx.Response:
    resp = await client.request(method, url, **kwargs)
    resp.raise_for_status()
    return resp
