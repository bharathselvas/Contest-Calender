import time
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

QUERY = """
query {
    allContests {
        title
        titleSlug
        startTime
        duration
    }
}
"""


@retry(
    wait=wait_exponential(multiplier=settings.retry_base_delay, min=1, max=10),
    stop=stop_after_attempt(settings.max_retries),
    retry=retry_if_exception_type((httpx.RequestError, httpx.HTTPStatusError)),
    reraise=True,
)
async def _fetch_with_retry(
    client: httpx.AsyncClient, url: str, **kwargs: Any
) -> httpx.Response:
    resp = await client.post(url, **kwargs)
    resp.raise_for_status()
    return resp


async def fetch_contests() -> list[Contest]:
    now = int(time.time())
    async with httpx.AsyncClient(timeout=settings.request_timeout) as client:
        resp = await _fetch_with_retry(
            client,
            "https://leetcode.com/graphql",
            json={"query": QUERY},
            headers={"Content-Type": "application/json"},
        )
        data = resp.json()

    contests = []
    for c in data.get("data", {}).get("allContests", []):
        start = c.get("startTime")
        if start and start > now:
            contests.append(
                {
                    "title": c["title"],
                    "start_time": start,
                    "duration": c.get("duration", 0),
                    "platform": "LeetCode",
                    "url": f"https://leetcode.com/contest/{c['titleSlug']}",
                }
            )
    return contests
