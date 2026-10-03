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
            "https://www.codechef.com/api/list/contests/all",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        data = resp.json()

        contests = []
        for c in data.get("future_contests", []):
            start = c.get("contest_start_date_iso")
            end = c.get("contest_end_date_iso")
            if not start or not end:
                continue

            start_dt = datetime.fromisoformat(start.replace("Z", "+00:00"))
            end_dt = datetime.fromisoformat(end.replace("Z", "+00:00"))
            start_ts = int(start_dt.timestamp())
            duration = int((end_dt - start_dt).total_seconds())

            if duration <= 0:
                continue

            contests.append(
                {
                    "title": c["contest_name"],
                    "start_time": start_ts,
                    "duration": duration,
                    "platform": "CodeChef",
                    "url": f"https://www.codechef.com/{c['contest_code']}",
                }
            )
        return contests
