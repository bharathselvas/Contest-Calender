from datetime import datetime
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
            "https://www.hackerearth.com/chrome-extension/events/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        data = resp.json()

    items = data.get("response", [])
    if isinstance(items, str):
        return []

    contests = []
    for c in items:
        if c.get("status") not in ("UPCOMING", "upcoming"):
            continue

        start_raw = c.get("start_tz")
        end_raw = c.get("end_tz")
        if not start_raw or not end_raw:
            continue

        start_clean = start_raw.replace(" ", "T").replace("+05:30", "+05:30")
        end_clean = end_raw.replace(" ", "T")

        start_dt = datetime.fromisoformat(start_clean)
        end_dt = datetime.fromisoformat(end_clean)
        start_ts = int(start_dt.timestamp())
        duration = int((end_dt - start_dt).total_seconds())

        if duration <= 0:
            continue

        contests.append(
            {
                "title": c["title"],
                "start_time": start_ts,
                "duration": duration,
                "platform": "HackerEarth",
                "url": c["url"],
            }
        )

    return contests
