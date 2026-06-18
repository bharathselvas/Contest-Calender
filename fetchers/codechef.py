import httpx
from datetime import datetime


async def fetch_contests():
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            "https://www.codechef.com/api/list/contests/all",
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=10,
        )
        resp.raise_for_status()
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

            contests.append({
                "title": c["contest_name"],
                "start_time": start_ts,
                "duration": duration,
                "platform": "CodeChef",
                "url": f"https://www.codechef.com/{c['contest_code']}",
            })
        return contests
