from typing import Any

import httpx

from config import settings

from ._http import request_with_retry

Contest = dict[str, Any]


async def fetch_contests() -> list[Contest]:
    async with httpx.AsyncClient(timeout=settings.request_timeout) as client:
        resp = await request_with_retry(
            client,
            "GET",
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
