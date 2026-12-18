from datetime import datetime
from typing import Any

import httpx
from bs4 import BeautifulSoup

from config import settings

from ._http import request_with_retry

Contest = dict[str, Any]


SECONDS_PER_HOUR = 3600
SECONDS_PER_MINUTE = 60
MIN_COLS = 3


def parse_duration(text: str) -> int:
    parts = text.strip().split(":")
    if len(parts) == 2:  # noqa: PLR2004
        return int(parts[0]) * SECONDS_PER_HOUR + int(parts[1]) * SECONDS_PER_MINUTE
    if len(parts) == 3:  # noqa: PLR2004
        return (
            int(parts[0]) * SECONDS_PER_HOUR
            + int(parts[1]) * SECONDS_PER_MINUTE
            + int(parts[2])
        )
    return 0


async def fetch_contests() -> list[Contest]:
    async with httpx.AsyncClient(timeout=settings.request_timeout) as client:
        resp = await request_with_retry(
            client,
            "GET",
            "https://atcoder.jp/contests/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        html = resp.text

    soup = BeautifulSoup(html, "html.parser")
    upcoming_table = soup.find("h3", string="Upcoming Contests")
    if not upcoming_table:
        return []

    table = upcoming_table.find_next("table")
    if not table:
        return []

    contests = []
    for row in table.find_all("tr")[1:]:
        tds = row.find_all("td")
        if len(tds) < MIN_COLS:
            continue

        time_text = tds[0].get_text(strip=True)
        link_tag = tds[1].find("a")
        name = tds[1].get_text(strip=True)
        duration_text = tds[2].get_text(strip=True)

        if not link_tag or not link_tag.get("href"):
            continue

        time_clean = time_text.replace("+0900", "+09:00")
        try:
            start_dt = datetime.fromisoformat(time_clean)
        except ValueError:
            continue
        start_ts = int(start_dt.timestamp())

        contests.append(
            {
                "title": name,
                "start_time": start_ts,
                "duration": parse_duration(duration_text),
                "platform": "AtCoder",
                "url": f"https://atcoder.jp{link_tag['href']}",
            }
        )

    return contests
