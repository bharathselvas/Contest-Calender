import logging
from datetime import datetime
from typing import Any

import httpx

from config import settings

from ._http import request_with_retry

logger = logging.getLogger(__name__)

Contest = dict[str, Any]


async def fetch_contests() -> list[Contest]:
    async with httpx.AsyncClient(timeout=settings.request_timeout) as client:
        resp = await request_with_retry(
            client,
            "GET",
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
        try:
            start_raw = c.get("start_tz")
            end_raw = c.get("end_tz")
            if not start_raw or not end_raw:
                continue

            start_dt = datetime.fromisoformat(start_raw.replace(" ", "T", 1))
            end_dt = datetime.fromisoformat(end_raw.replace(" ", "T", 1))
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
        except (KeyError, TypeError, ValueError) as e:
            logger.warning("Skipping malformed HackerEarth contest: %s", e)

    return contests
