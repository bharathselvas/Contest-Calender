from typing import Any

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from config import settings

Contest = dict[str, Any]


@retry(
    wait=wait_exponential(multiplier=settings.retry_base_delay, min=1, max=10),
    stop=stop_after_attempt(settings.max_retries),
    retry=retry_if_exception_type((httpx.RequestError, httpx.HTTPStatusError)),
    reraise=True,
)
async def _fetch_with_retry(
    client: httpx.AsyncClient, url: str, **kwargs: Any
) -> httpx.Response:
    resp = await client.get(url, **kwargs)
    resp.raise_for_status()
    return resp


async def fetch_contests() -> list[Contest]:
    async with httpx.AsyncClient(timeout=settings.request_timeout) as client:
        resp = await _fetch_with_retry(
            client,
            "https://codeforces.com/api/contest.list",
        )
        data = resp.json()
        if data.get("status") != "OK":
            return []

        return [
            {
                "title": c["name"],
                "start_time": c["startTimeSeconds"],
                "duration": c["durationSeconds"],
                "platform": "Codeforces",
                "url": f"https://codeforces.com/contest/{c['id']}",
            }
            for c in data.get("result", [])
            if c.get("phase") == "BEFORE"
        ]
