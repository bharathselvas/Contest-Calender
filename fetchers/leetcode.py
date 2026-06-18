import time
import httpx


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


async def fetch_contests():
    now = int(time.time())
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            "https://leetcode.com/graphql",
            json={"query": QUERY},
            headers={"Content-Type": "application/json"},
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()

    contests = []
    for c in data.get("data", {}).get("allContests", []):
        start = c.get("startTime")
        if start and start > now:
            contests.append({
                "title": c["title"],
                "start_time": start,
                "duration": c.get("duration", 0),
                "platform": "LeetCode",
                "url": f"https://leetcode.com/contest/{c['titleSlug']}",
            })
    return contests
