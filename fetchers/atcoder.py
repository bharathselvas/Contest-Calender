import re
import httpx
from datetime import datetime, timezone


def parse_duration(text):
    parts = text.strip().split(":")
    if len(parts) == 2:
        return int(parts[0]) * 3600 + int(parts[1]) * 60
    if len(parts) == 3:
        return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
    return 0


async def fetch_contests():
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            "https://atcoder.jp/contests/",
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=10,
        )
        resp.raise_for_status()
        html = resp.text

    match = re.search(r"Upcoming Contests.*?</table>", html, re.DOTALL)
    if not match:
        return []

    section = match.group(0)
    rows = re.findall(r"<tr>(.*?)</tr>", section, re.DOTALL)

    contests = []
    for row in rows[1:]:
        tds = re.findall(r"<td[^>]*>(.*?)</td>", row, re.DOTALL)
        if len(tds) < 3:
            continue

        time_text = re.sub(r"<[^>]+>", "", tds[0]).strip()
        link = re.search(r'href="([^"]+)"', tds[1])
        name = re.sub(r"<[^>]+>", "", tds[1]).strip()
        duration_text = re.sub(r"<[^>]+>", "", tds[2]).strip()

        if not link:
            continue

        time_clean = time_text.replace("+0900", "+09:00").replace("+0900", "+09:00")
        start_dt = datetime.fromisoformat(time_clean)
        start_ts = int(start_dt.timestamp())

        contests.append({
            "title": name,
            "start_time": start_ts,
            "duration": parse_duration(duration_text),
            "platform": "AtCoder",
            "url": f"https://atcoder.jp{link.group(1)}",
        })

    return contests
