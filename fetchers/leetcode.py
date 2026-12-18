import time
from typing import Any

import httpx

from config import settings

from ._http import request_with_retry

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


async def fetch_contests() -> list[Contest]:
    now = int(time.time())
    async with httpx.AsyncClient(timeout=settings.request_timeout) as client:
        resp = await request_with_retry(
            client,
            "POST",
            "https://leetcode.com/graphql",
            json={"query": QUERY},
            headers={"Content-Type": "application/json"},
        )
        data = resp.json()

    contests = []
    for c in (data.get("data") or {}).get("allContests") or []:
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
