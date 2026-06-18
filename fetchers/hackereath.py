import httpx
from datetime import datetime


async def fetch_contests():
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            "https://www.hackerearth.com/chrome-extension/events/",
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=10,
        )
        resp.raise_for_status()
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

        contests.append({
            "title": c["title"],
            "start_time": start_ts,
            "duration": duration,
            "platform": "HackerEarth",
            "url": c["url"],
        })

    return contests
