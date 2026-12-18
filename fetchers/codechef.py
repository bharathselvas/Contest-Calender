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
            "https://www.codechef.com/api/list/contests/all",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        data = resp.json()

        contests = []
        for c in data.get("future_contests", []):
            try:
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
            except (KeyError, TypeError, ValueError) as e:
                logger.warning("Skipping malformed CodeChef contest: %s", e)
        return contests
