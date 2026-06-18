import httpx


async def fetch_contests():
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            "https://codeforces.com/api/contest.list", timeout=10
        )
        resp.raise_for_status()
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
